"""Pause menu: items, records, objectives, settings; message log."""
from __future__ import annotations

import math

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene

from .common import ListMenu, SettingsPanel, dim_background, fmt_time, header

W, H = config.SCREEN_W, config.SCREEN_H

TABS = [("items", "소지품"), ("docs", "기록"), ("goals", "목표"), ("settings", "설정"), ("title", "타이틀로")]


class MenuScene(Scene):
    transparent = True

    def __init__(self, app, world):
        super().__init__(app)
        self.world = world
        self.tab = ListMenu(TABS, 14, 50, 104, 22)
        self.focus = "tabs"
        self.sub: ListMenu | None = None
        self.settings_panel = None
        self.k = 0.0
        self.confirm_title = False
        self.t = 0
        self.items_db = assets.load_json("db/items.json")
        self.docs_db = assets.load_json("db/documents.json")

    # ------------------------------------------------------------------
    def _open_sub(self):
        key = TABS[self.tab.index][0]
        st = self.world.state
        if key == "items":
            self.sub = ListMenu(list(st.item_order), 134, 50, 230, 20, 12)
        elif key == "docs":
            self.sub = ListMenu(list(reversed(st.documents)), 134, 50, 230, 20, 12)
        elif key == "goals":
            return False
        elif key == "settings":
            self.settings_panel = SettingsPanel(self.app, 134, 48, 380)
        elif key == "title":
            self.sub = ListMenu([("no", "계속하기"), ("yes", "타이틀 화면으로")], 134, 72, 200, 20)
        return True

    def update(self):
        self.t += 1
        self.k = min(1.0, self.k + 0.15)
        inp = self.inp
        if self.focus == "tabs":
            r = self.tab.update(inp)
            if r == "cancel" or inp.triggered("menu"):
                inp.consume()
                self.finish()
            elif r == "ok":
                if self._open_sub():
                    self.focus = "sub"
        elif self.settings_panel:
            if self.settings_panel.update(inp) == "back":
                self.settings_panel = None
                self.focus = "tabs"
        elif self.sub:
            key = TABS[self.tab.index][0]
            r = self.sub.update(inp)
            if r == "cancel":
                self.sub = None
                self.focus = "tabs"
            elif r == "ok":
                if key == "items":
                    self.use_item(self.sub.items[self.sub.index])
                elif key == "docs":
                    from .document import DocumentScene
                    self.app.push(DocumentScene(self.app, self.sub.items[self.sub.index]))
                elif key == "title":
                    if self.sub.items[self.sub.index][0] == "yes":
                        from .title import TitleScene
                        audio.bgm(None, 600)
                        audio.bgs(None, 600)
                        audio.loop("heartbeat", None)
                        self.app.replace(TitleScene(self.app))
                        return
                    self.sub = None
                    self.focus = "tabs"

    def use_item(self, item_id):
        st = self.world.state
        it = self.items_db.get(item_id, {})
        use = it.get("use")
        if not use:
            audio.se("error", 0.4)
            self.world.notify(it.get("hint", "여기서는 사용할 수 없다."))
            return
        if use == "battery":
            if st.battery >= 99.5:
                self.world.notify("배터리가 이미 가득 차 있다.", "battery")
                return
            st.battery = 100.0
            st.flashlight = True
            st.take(item_id)
            audio.se("switch")
            self.world.notify("손전등 배터리를 교체했다.", "battery")
        elif use == "trap":
            why = self.world.traps.can_place() if not self.world.player.moving else None
            if why and why != "지금은 설치할 수 없다.":
                audio.se("error", 0.4)
                self.world.notify(why, "trap")
                return
            # close the menu, then set it at my feet
            self.finish()
            self.world.traps.place()
            return
        elif use == "read":
            from .document import DocumentScene
            st.add_document(it["doc"])
            self.app.push(DocumentScene(self.app, it["doc"]))
        self.sub.items = list(st.item_order)
        self.sub.index = min(self.sub.index, max(0, len(self.sub.items) - 1))

    # ------------------------------------------------------------------
    def draw(self, surf):
        dim_background(surf, int(170 * self.k))
        off = int((1 - self.k) * 30)
        st = self.world.state
        # left: tabs
        surf.blit(ui.window(116, 132), (8 - off, 42))
        self.tab.draw(surf, lambda t: t[1], active=self.focus == "tabs")
        # status card
        surf.blit(ui.window(116, 108), (8 - off, 182))
        face = assets.image("faces/hero_normal")
        surf.blit(pygame.transform.scale(face, (38, 38)), (16 - off, 190))
        surf.blit(assets.text("정비 기사", "bold", ui.INK), (60 - off, 192))
        dev = int(st.var("dev"))
        surf.blit(assets.text(f"기록 이탈 {dev}" if dev else "기록대로", "small", ui.AMBER if dev else ui.DIM), (60 - off, 208))
        surf.blit(assets.image("icons/trap"), (16 - off, 230))
        surf.blit(assets.text(f"잔향 덫 ×{st.count('trap')}  [G]", "small", ui.INK if st.has("trap") else ui.DIM),
                  (36 - off, 231))
        if st.has_flashlight:
            self._bar(surf, 16 - off, 256, 100, st.battery / 100, (190, 180, 120), "배터리")
        surf.blit(assets.text("플레이 " + fmt_time(st.playtime), "small", ui.DIM), (16 - off, 274))
        # map name
        surf.blit(assets.text(self.world.map.name, "small", ui.DIM), (W - 10 - assets.font("small").size(self.world.map.name)[0], 10))
        key = TABS[self.tab.index][0]
        # right panel
        surf.blit(ui.window(W - 136, H - 52), (128 + off, 42))
        if key == "items":
            self._draw_items(surf, st)
        elif key == "docs":
            self._draw_docs(surf, st)
        elif key == "goals":
            self._draw_goals(surf, st)
        elif key == "settings":
            if self.settings_panel:
                self.settings_panel.draw(surf)
            else:
                surf.blit(assets.text("확인 키로 설정을 엽니다.", "body", ui.DIM), (140, 54))
        elif key == "title":
            surf.blit(assets.text("저장하지 않은 진행은 사라집니다.", "body", ui.DIM), (140, 52))
            if self.sub:
                self.sub.draw(surf, lambda r: r[1])

    def _hp_word(self, hp):
        return "양호" if hp > 70 else "부상" if hp > 35 else "위험"

    def _bar(self, surf, x, y, w, k, col, label):
        surf.blit(assets.text(label, "small", ui.DIM), (x, y - 2))
        bx = x + 40
        pygame.draw.rect(surf, (20, 20, 24), (bx, y + 2, w - 40, 6))
        pygame.draw.rect(surf, col, (bx, y + 2, int((w - 40) * max(0, min(1, k))), 6))
        pygame.draw.rect(surf, (70, 70, 76), (bx - 1, y + 1, w - 38, 8), 1)

    def _draw_items(self, surf, st):
        ids = list(st.item_order)
        if not ids:
            surf.blit(assets.text("아무것도 가지고 있지 않다.", "body", ui.DIM), (140, 54))
            return
        m = self.sub or ListMenu(ids, 134, 50, 230, 20, 12)

        def label(i):
            it = self.items_db.get(i, {})
            n = st.count(i)
            return f"   {it.get('name', i)}" + (f"  ×{n}" if n > 1 else "")
        m.draw(surf, label, active=self.sub is not None)
        for k in range(m.top, min(len(m.items), m.top + m.rows)):
            ic = self.items_db.get(m.items[k], {}).get("icon")
            if ic and assets.has_image("icons/" + ic):
                surf.blit(assets.image("icons/" + ic), (m.x + 6, m.y + (k - m.top) * m.row_h + 2))
        sel = m.items[min(m.index, len(m.items) - 1)]
        it = self.items_db.get(sel, {})
        x0 = 374
        pygame.draw.line(surf, (60, 60, 66), (x0 - 6, 52), (x0 - 6, H - 20))
        if it.get("icon") and assets.has_image("icons/" + it["icon"]):
            surf.blit(pygame.transform.scale(assets.image("icons/" + it["icon"]), (32, 32)), (x0, 54))
        surf.blit(assets.text(it.get("name", sel), "bold", ui.AMBER), (x0 + 40, 56))
        surf.blit(assets.text({"key": "열쇠", "quest": "중요 물품", "use": "소모품", "doc": "기록"}.get(it.get("type"), ""), "small", ui.DIM), (x0 + 40, 72))
        y = 96
        for line in ui.wrap_plain(it.get("desc", ""), W - x0 - 18):
            surf.blit(assets.text(line, "body", ui.INK), (x0, y))
            y += 16
        if it.get("use"):
            surf.blit(assets.text("확인 키: 사용", "small", ui.CYAN), (x0, H - 34))

    def _draw_docs(self, surf, st):
        docs = list(reversed(st.documents))
        if not docs:
            surf.blit(assets.text("아직 확보한 기록이 없다.", "body", ui.DIM), (140, 54))
            return
        m = self.sub or ListMenu(docs, 134, 50, 230, 20, 12)
        m.draw(surf, lambda d: self.docs_db.get(d, {}).get("title", d), active=self.sub is not None)
        sel = m.items[min(m.index, len(m.items) - 1)]
        d = self.docs_db.get(sel, {})
        x0 = 374
        pygame.draw.line(surf, (60, 60, 66), (x0 - 6, 52), (x0 - 6, H - 20))
        surf.blit(assets.text(d.get("title", sel), "bold", ui.AMBER), (x0, 54))
        surf.blit(assets.text(d.get("where", ""), "small", ui.DIM), (x0, 70))
        y = 90
        for line in ui.wrap_plain(d.get("body", ""), W - x0 - 18)[:14]:
            surf.blit(assets.text(line, "small", ui.INK), (x0, y))
            y += 13
        surf.blit(assets.text("확인 키: 전체 보기", "small", ui.CYAN), (x0, H - 34))

    def _draw_goals(self, surf, st):
        y = 52
        qdb = self.world.quests_db["quests"]
        cur_q, cur_o = self.world.current_objective()
        for q in qdb:
            started = q["id"] in st.quests_done or q is cur_q or (q.get("optional") and any(o["id"] in st.objectives_done for o in q["objectives"]))
            if not started:
                continue
            done = q["id"] in st.quests_done
            col = ui.DIM if done else (ui.CYAN if q.get("optional") else ui.AMBER)
            tag = "[완료] " if done else ("[선택] " if q.get("optional") else "")
            surf.blit(assets.text(tag + q["title"], "bold", col), (140, y))
            y += 16
            if not done:
                for line in ui.wrap_plain(q.get("desc", ""), W - 170)[:3]:
                    surf.blit(assets.text(line, "small", ui.DIM), (148, y))
                    y += 13
                for o in q["objectives"]:
                    ok = o["id"] in st.objectives_done
                    mark = "■" if ok else "□"
                    surf.blit(assets.text(f"{mark} {o['text']}", "small", ui.DIM if ok else ui.INK), (152, y))
                    y += 13
            y += 6
            if y > H - 30:
                break


class LogScene(Scene):
    transparent = True

    def __init__(self, app, log):
        super().__init__(app)
        self.log = log
        self.scroll = 0

    def update(self):
        inp = self.inp
        if inp.triggered("cancel") or inp.triggered("log") or inp.triggered("ok"):
            inp.consume()
            self.finish()
        if inp.repeat("up"):
            self.scroll = min(max(0, len(self.log) - 1), self.scroll + 1)
        if inp.repeat("down"):
            self.scroll = max(0, self.scroll - 1)

    def draw(self, surf):
        dim_background(surf, 200)
        header(surf, "대사 기록")
        y = H - 24
        entries = self.log[: len(self.log) - self.scroll] if self.scroll else self.log
        for who, text in reversed(entries):
            lines = ui.wrap_plain(text, W - 140)
            h = len(lines) * 15
            y -= h + 6
            if y < 40:
                break
            surf.blit(assets.text(who or "", "bold", ui.AMBER), (16, y))
            for i, ln in enumerate(lines):
                surf.blit(assets.text(ln, "body", ui.INK), (110, y + i * 15))
        surf.blit(assets.text("↑↓ 스크롤   Q/X 닫기", "small", ui.DIM), (W - 130, 16))
