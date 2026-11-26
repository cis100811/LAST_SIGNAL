# Legacy v1.9.0 digest

## Quests
- **q01_find_exit** 통제팀의 마지막 호출 (opt=False): 통제팀이 대피한 뒤 여섯 시간이 지났다. 정비 기사인 나는 로비에 남았다. 출구의 전력과 연락 수단을 확인한다.
  - inspect_exit: 출입문과 정전 안내 조사  [prologue:power_required]
- **q02_restore_power** 비상 회선 복구 (opt=False): 정비 열쇠와 예비 물자를 회수한다. 발전 구역에서 연료 라인의 공기를 빼고 허용 부하를 맞춘 뒤 시동을 검증한다. 현장 명판에 회선별 부하와 시동 조건이 적혀 있다.
  - find_generator: 승강기실 정비 출입문을 지나 발전기실 찾기  [room:power:generator_room]
  - get_fuel: 중앙 창고의 밀봉 연료통 확보  [item:fuel_can]
  - get_fuse: 중앙 창고의 예비 산업용 퓨즈 확보  [item:fuse]
  - get_key: 보안실 데스크 옆의 정비 열쇠 확보  [item:security_key]
  - start_generator: 연료 압력·비상 부하 검증 후 발전기 시동  [system:power_emergency]
- **q03_reach_research** 살아난 연구 회선 (opt=False): 발전기는 정상이다. 외부 통신 대신 연구동에서 같은 호출이 돌아온다. 응답한 사람이 있는지 확인한다.
  - enter_research: 연구동 진입  [map:research]
  - response: 관찰실 방송 단말에서 응답 확인  [action:research_response]
- **q04_trace_signal** 목소리의 원본 (opt=False): 무전의 주장과 독립 기록, 실제 회선 반응을 대조한다. 통전의 밝은 정면 통로와 격리의 조용한 정비 연결로 중 접근법을 선택하고 자료실 장치에서 원본과 인계 자료를 함께 회수한다.
  - terminal: 독립 기록과 실제 회선 시험으로 호출 검증  [system:research_terminal]
  - drive: 선택한 경로로 자료실 원본 장치에서 인계 자료 회수  [item:archive_drive]
- **q05_medical_records** 인계란의 서명 (opt=False): 도면 밖의 B-3로 내려가는 릴레이는 의료동에 있다. 격리 기록에는 사고 전 내 업무의 흔적도 남아 있다.
  - enter_medical: 의료동 진입  [map:medical]
  - staff_record: 직원실 릴레이 메모 확인  [document:staff_relay]
  - identity: 격리실에서 인계 서명 확인  [document:player_record]
  - coil: 약품 보관실 릴레이 코일 확보  [item:relay_coil]
- **q06_repair_lift** B-3 승강 회로 (opt=False): 직원 메모의 출력선 표식과 패널 단자 용도를 대조한다. 릴레이 코일을 설치하고 세 회로의 연속성을 검전해 지하 승강기를 복구한다.
  - install: 릴레이 코일 설치  [system:relay_installed]
  - circuit: 출력선과 단자를 대조해 승강 회로 복구  [system:lift_online]
- **q07_reach_containment** 도면 아래의 층 (opt=False): 손상된 냉각 회로의 공급·복귀 배관을 바꾼다. 펌프와 복귀 저항을 조절해 압력 범위와 차압 조건을 함께 만족시킨다.
  - enter_basement: 지하 진입  [map:basement]
  - cooling: 냉각 회로의 공급·복귀 압력 안정화  [system:coolant_stable]
  - reach_containment: 격납실로 이동  [room:basement:containment]
- **q08_unlock_core** 핵심 접근권 (opt=False): 격납실에는 핵심 키와 차단 절차가 남아 있다. 회선을 끄기 전에 출구와 원본 자료에 미치는 영향을 확인한다.
  - key: 핵심 키 확보  [item:core_key]
  - protocol: 격납실 핵심 차단 절차 확인  [document:core_shutdown]
  - entry: 격납실 핵심 출입문 열기  [system:core_access]
- **q09_last_signal** 마지막 신호 (opt=False): 신호를 남기고 탈출할 수도, 전원을 끊을 수도 있다. 확보한 원본이 충분하면 먼저 밖으로 증거를 보낼 수 있다.
  - status: 핵심 제어기 상태 확인  [action:core_console]
  - decision: 핵심 제어기에서 신호 처리 선택  [ending:selected]
- **q10_leave** 시설 밖으로 (opt=False): 내 선택이 회선과 자료에 남긴 결과를 확인한다.
  - ending: 선택한 결과와 출구 확인  [ending:complete]
- **opt_evidence** 독립 증거 (opt=True): 시간 역전과 목소리의 반복을 외부에서 검증하려면 연구동 기록 두 종류, 의료동 관찰 기록과 원본 드라이브가 필요하다.
  - evidence1: 아직 말하지 않은 문장  [document:lab_warning]
  - evidence2: 역전된 수신 시각  [document:reversal_log]
  - evidence3: 격리 관찰 기록  [document:patient_zero]
  - drive: 자료실 기록 드라이브 확보  [item:archive_drive]
- **opt_supplies** 남겨진 보급 (opt=True): 불을 오래 켜거나 추격을 겪으면 보급이 필요하다. 휴게실과 각 구역의 작업 공간을 확인한다.
  - battery: 교체 배터리 발견  [acquired:battery]
  - medicine: 회복 약품 발견  [acquired:medicine]
  - safe_room: 휴게실 안전 공간 확인  [room:central:lounge]

## Endings
{
"version": 1,
"endings": [
{
"id": "escape",
"title": "잔향",
"choice": "출구에 전력 우회 공급",
"description": "지상으로 탈출합니다. 핵심 시스템과 반복 신호는 계속 켜져 있습니다.",
"final_text": "무전기에서 내가 아직 하지 않은 대답이 들렸다.",
"label": "ENDING 01",
"consequence": "탈출 완료 · 핵심 회선 가동 · 반복 신호 지속",
"aftermath": "나는 시설을 벗어났다. 신호는 내 뒤를 따라왔다."
},
{
"id": "shutdown",
"title": "침묵",
"choice": "핵심 회로 차단",
"description": "신호와 수신체를 멈추고 수동 출구로 탈출합니다. 실험 원본은 소실됩니다.",
"final_text": "바람은 아무 말도 되돌려 주지 않았다.",
"label": "ENDING 02",
"consequence": "핵심 차단 · 수신체 정지 · 실험 원본 소실",
"aftermath": "시설은 침묵했다. 무엇이 있었는지 증명할 원본도 사라졌다."
},
{
"id": "witness",
"title": "마지막 증언",
"choice": "증거 전송 후 차단",
"description": "증거와 원본을 전송한 뒤 핵심을 끕니다. 바깥에서 기록을 검증할 수 있습니다.",
"final_text": "내 대답이 나오기 전, 녹음에는 11초 동안 아무 소리도 없었다.",
"label": "ENDING 03",
"consequence": "외부 수신 확인 · 증거 보존 · 핵심 차단",
"aftermath": "시설은 멈췄지만, 무슨 일이 있었는지 확인할 기록은 남았다."
}
]
}

## Items
- {"id": "security_key", "name": "정비 출입 열쇠", "description": "보안실에서 회수한 기계식 열쇠. 승강기실 정비 출입문과 발전기실 제어함에 사용하며 계속 보관한다.", "usage_hint": "승강기실 정비 출입문 앞에서 E로 열고, 중앙 창고의 퓨즈·연료를 발전기실 제어함에 가져갑니다. 열쇠는 보관됩니다.", "icon": "key", "type": "KEY", "usable": false, "quest": true, "max_stack": 1}
- {"id": "fuse", "name": "예비 산업용 퓨즈", "description": "중앙 창고의 예비 산업용 퓨즈. 발전기실 제어함에서 연료통과 함께 투입해 비상 회로를 복구한다.", "usage_hint": "발전 구역의 압력 배출기와 전기 제어실 부하를 조정한 뒤 발전기 계기에서 시동을 검증합니다. 승인될 때만 퓨즈·연료가 한 쌍 소비됩니다.", "icon": "fuse", "type": "QUEST", "usable": false, "quest": true, "max_stack": 1}
- {"id": "fuel_can", "name": "발전기 연료통", "description": "중앙 창고의 밀봉 연료통. 발전기실 제어함에서 예비 퓨즈와 함께 투입한다.", "usage_hint": "발전 구역의 압력 배출기와 전기 제어실 부하를 조정한 뒤 발전기 계기에서 시동을 검증합니다. 승인될 때만 퓨즈·연료가 한 쌍 소비됩니다.", "icon": "fuel", "type": "QUEST", "usable": false, "quest": true, "max_stack": 1}
- {"id": "battery", "name": "손전등 배터리", "description": "손전등을 최대 100까지 충전하는 교체 배터리. 완충 상태에서는 사용하지 않는다.", "usage_hint": "TAB에서 선택한 뒤 사용하면 손전등을 최대 100까지 충전합니다. 완충 상태에서는 소비되지 않습니다.", "icon": "battery", "type": "BATTERY", "usable": true, "quest": false, "max_stack": 5, "refill_amount": 100}
- {"id": "maintenance_note", "name": "정비 담당자의 기록", "description": "정전 시 승강기실의 정비 출입문은 기계식 잠금으로 전환된다. 예비 열쇠는 보안실 데스크 옆에 있다.\n\n발전 구역 점검 전 창고의 예비 퓨즈와 밀봉 연료통을 확보할 것. 중앙 배전반에서 진입로를 확인하고, 발전기실 제어함에서 비상 전원을 가동한다.\n\n마지막 인계: B-3 통로에서 반복되는 금속음을 들었다. 장비를 멈춰도 계속되었다.", "icon": "document", "type": "DOCUMENT", "us
- {"id": "toolbox", "name": "정비 공구함", "description": "선택적으로 회수하는 정비 장비. 절연 드라이버와 기본 공구의 손잡이에 그을음이 남아 있다. 비상 회선 복구에 필요한 물자는 정비 열쇠·예비 퓨즈·밀봉 연료통이다.", "usage_hint": "선택 보관 물품입니다. 장치에 투입하거나 소비하지 않습니다. 비상 발전기는 정비 열쇠·퓨즈·연료통으로 가동합니다.", "icon": "tools", "type": "TOOLS", "usable": false, "quest": false, "max_st
- {"id": "archive_drive", "name": "검증 기록 드라이브", "description": "연구동의 원본 시각 기록. 외부 증언 전송에 필요한 자료다.", "usage_hint": "핵심 제어 콘솔에서 연구·의료 기록과 함께 증거 전송을 선택할 때 사용합니다. 드라이브는 소지품에 보관됩니다.", "icon": "document", "type": "QUEST", "usable": false, "quest": true, "max_stack": 1}
- {"id": "medical_card", "name": "의료동 출입 카드", "description": "의료동 출입을 허용하는 카드. 사용한 뒤에도 보관한다.", "usage_hint": "중앙 의료 출입문 앞에서 E로 의료동에 진입합니다. 연구 기록과 원본 드라이브도 필요하며 카드는 보관됩니다.", "icon": "key", "type": "KEY", "usable": false, "quest": true, "max_stack": 1}
- {"id": "relay_coil", "name": "승강기 릴레이 코일", "description": "의료동에서 분리해 보관한 승강기 릴레이. 중앙 승강기실 회로 패널에 설치한다.", "usage_hint": "중앙 승강기 패널에서 한 번 설치합니다. 세 출력선을 단자에 연결하고 검전해야 승강기가 가동됩니다.", "icon": "fuse", "type": "QUEST", "usable": false, "quest": true, "max_stack": 1}
- {"id": "core_key", "name": "핵심 제어 열쇠", "description": "B-3 핵심 전실의 기계식 접근권. 차단 절차를 확인한 뒤 사용한다.", "usage_hint": "B-3 격납실 핵심 출입문에서 E로 핵심 전실에 진입합니다. 냉각 회선 안정과 차단 절차 확인이 필요하며 열쇠는 보관됩니다.", "icon": "key", "type": "KEY", "usable": false, "quest": true, "max_stack": 1}
- {"id": "medicine", "name": "응급 회복 약품", "description": "체력을 40 회복한다. 체력이 가득 차면 사용하지 않는다.", "usage_hint": "TAB에서 선택한 뒤 사용하면 체력을 40 회복합니다. 체력이 가득 차거나 사망한 상태에서는 소비되지 않습니다.", "icon": "medicine", "type": "CONSUMABLE", "usable": true, "quest": false, "max_stack": 5, "heal_amount": 40}
- {"id": "security_shift", "name": "야간 출입 기록", "description": "마지막 정상 근무: 통제팀 네 명, 시설 정비 기사 한 명. B-3의 원격 폐쇄 점검은 정비 기사에게 배정되었다. 인계 절차의 마지막 칸에는 무전 응답 확인이 필요하다고 적혀 있다.\n\n사고 후 같은 출입 번호가 서로 다른 복도에 기록되었다. 경보 당시 도어 센서는 이미 통신을 잃었다. 기록만으로 사람의 위치를 단정하지 말 것.", "icon": "document", "type": "DOCUMENT", "usable": t
- {"id": "fuse_label", "name": "퓨즈 교체 표찰", "description": "비상 발전기 명판 / 출력 제한 6A\n\n냉각 보호 2A, 연구 회선 3A, 정비 승강 부하 4A. 냉각 보호가 끊기면 시동할 수 없다. 정비 승강 부하는 지하 승강기의 별도 릴레이와 다른 회선이다.\n\n장시간 정지한 연료 라인은 공기가 찬다. 연료 보관실 압력 배출기로 공기를 빼고, 전기 제어실의 부하를 나눈 뒤 발전기에서 절연을 검증할 것. 퓨즈와 밀봉 연료는 시동이 승인될 때만 투입된다.", "icon": "document
- {"id": "shutdown_order", "name": "통제팀 전원 격리 기록", "description": "보호 차단기가 떨어진 뒤 통제팀은 B-3 회선을 수동으로 격리했다. 정비 기사의 무전은 격리 명령 뒤에도 응답을 요청하고 있었다.\n\n전력 상실은 첫 대응이었다. 신호가 사라진 원인은 확인하지 못했다. 비상 발전기 재시동 시 분리된 연구 회선이 다시 살아날 수 있다.", "icon": "document", "type": "DOCUMENT", "usable": true, "quest": false, "max_stack
- {"id": "lab_schedule", "name": "독립 수신 점검 기록", "description": "연구 회선 / 독립 시험 기록\n\n시설 방송은 지금 응답하는 사람처럼 안내한다. 그러나 이 점검지는 별도 전원의 수신기에 봉인된 파형이다. 현장 시험에서는 새 표식을 보낸 뒤 응답에 그 표식이 포함되는지 대조한다. 시설 시계는 정전 때 보정되었으므로 시간 숫자만으로 판단하지 말 것.\n\n통전 시험: 새 표식 이후에도 봉인된 이전 호출의 파형이 그대로 반복되었다. 격리 시험: 주회선 전압이 0V인데 별도 전원 수신기에 같
- {"id": "lab_warning", "name": "아직 말하지 않은 문장", "description": "관찰 로그: 연구원이 다음 질문을 준비하는 동안 수신기는 그 문장을 먼저 재생했다. 녹음 장치와 무전기는 서로 연결되지 않았다.\n\n실험 담당자는 장치의 오류라 기록했다. 다음 날 같은 문장의 억양과 숨소리까지 일치했다. 이 기록은 독립된 증거로 보관한다.", "icon": "document", "type": "DOCUMENT", "usable": true, "quest": false, "max_stack": 1}
- {"id": "reversal_log", "name": "역전된 수신 시각", "description": "시설 시계는 정전 당시 11초 보정되었다. 이 시계만으로는 발신과 수신의 순서를 확정할 수 없다.\n\n독립 시계 대조: 수신 02:16:08, 발신 02:16:19. 시설 시계와 별도로 비교해도 수신이 11초 먼저다.\n\n격리 회선에서 반복되는 신호는 통제팀의 실제 호출과 구분해야 한다. 검증 원본은 자료실 기록 드라이브에 있으며 이 로그와 함께 외부로 전송할 수 있다.", "icon": "document", "type":
- {"id": "experiment_report", "name": "생체 관측 보고", "description": "생체 관측 보고 / 마지막 정상 세션\n\n전파 지연을 재던 회선에서 연구원의 동작과 닮은 전류가 반복되었다. 접점의 반응은 연구원이 관측 의자에서 일어난 뒤에도 계속됐다.\n\n연구 회선을 분리한 뒤 복도에서 같은 주기의 금속음이 들렸다. 관측 장치와 복도의 형체 사이의 관계는 확인하지 못했다.", "icon": "document", "type": "DOCUMENT", "usable": true, "quest": fa
- {"id": "log_basement", "name": "도면 밖의 B-3", "description": "공개 도면의 마지막 층 아래에 B-3 격납실이 있다. 지하 승강기는 별도 릴레이와 냉각 회로를 사용한다.\n\n의료동에 분리된 릴레이 코일을 보관했다. 원본 기록 장치의 인계함에 동봉된 의료 출입 카드로 이동하고, 중앙 승강기 패널에서 회로를 복구하라.", "icon": "document", "type": "DOCUMENT", "usable": true, "quest": false, "max_stack": 1}
- {"id": "staff_relay", "name": "직원실 릴레이 메모", "description": "승강기 회로 / 분리한 출력선\n\nR 표식은 릴레이 코일을 구동하는 전원선이다. L 표식은 릴레이 뒤에서 승강 모터를 움직인다. C 표식은 냉각 감지기의 보호 신호이며 동력선이 아니다.\n\n단자의 용도는 중앙 패널에 새겨져 있다. 같은 출력선을 두 입력에 연결하면 단락한다. 코일은 약품 보관실에서 회수해 한 번만 설치하며, 잘못 연결한 선은 검전 뒤 다시 바꿀 수 있다.", "icon": "document", "type":
- {"id": "patient_zero", "name": "격리 관찰 기록", "description": "격리 관찰 기록 / 원본 봉인\n\n마지막 연구원이 나간 뒤에도 생체 관측 접점이 반응했다. 무전기가 목소리를 재생하면 복도의 금속음이 가까워졌고, 송신을 멈추면 한동안 위치가 바뀌지 않았다.\n\n관찰 시각은 연구동의 독립 시계와 대조할 수 있도록 보존한다. 사람이 응답한 것으로 처리하지 말 것.", "icon": "document", "type": "DOCUMENT", "usable": true, "quest": false,
- {"id": "player_record", "name": "자신의 서명", "description": "야간 건강 점검 / 시설 정비 기사\n\nB-3 원격 폐쇄 회선 점검 인계란에 내 서명이 있다. 점검표 마지막 항목은 «무전 응답 후 통제팀에 회선 인계». 완료 칸은 비어 있다.\n\n마지막 수신 장소는 로비 통로. 격리 명령 직후에도 통제실에 응답을 요청한 사람은 나였다. 무전은 거기서 끊겼다. 그 뒤의 여섯 시간은 기억나지 않는다.", "icon": "document", "type": "DOCUMENT", "usable": 
- {"id": "valve_order", "name": "냉각 회로 우회 표", "description": "냉각 회로 / 계기 점검표\n\n주 열교환기가 찌그러져 공급 압력이 높다. 보조 열교환기는 아직 손상되지 않았다. A는 공급 분기, B는 복귀 분기다. 나가는 물만 열어서는 순환하지 않는다.\n\n펌프 계기에서 공급과 복귀가 각각 40–60kPa, 두 압력의 차이가 8kPa 이하인지 확인한다. 복귀 미세조절은 저항을 바꾸며 펌프 단계는 양쪽 압력을 함께 높인다. 정상 계기가 나오면 순환 검증으로 안전 잠금을 해제한다.", "i
- {"id": "core_shutdown", "name": "핵심 차단 절차", "description": "핵심 전원을 차단하면 반복 신호와 관측 장치의 활동은 멎는다. 비상 출구의 기계식 개방은 별도 회로로 유지된다.\n\n실험 원본은 차단과 함께 소실된다. 외부에 증거를 남기려면 연구 로그 세 종류와 기록 드라이브를 먼저 전송해야 한다. 핵심 키는 옆 제어함에 있다.", "icon": "document", "type": "DOCUMENT", "usable": true, "quest": false, "max_stack": 1}
- {"id": "transmission_protocol", "name": "외부 전송 절차", "description": "외부 전송 절차\n\n출구로 전력을 우회하면 핵심 회선이 켜진 채 시설을 떠날 수 있다. 핵심 차단은 반복 신호를 멈추지만 실험 원본도 지운다. 수동 출구는 차단 후에도 개방된다.\n\n외부 검증에 필요한 자료: «아직 말하지 않은 문장», «역전된 수신 시각», «격리 관찰 기록», 기록 드라이브. 수신 확인을 받은 뒤 핵심 회로를 차단한다.", "icon": "document", "type": "DOCUMEN

## Documents
- {"id": "maintenance_note", "title": "정비 담당자의 기록", "map_id": "central", "anchor": null, "body": "정전 시 승강기실의 정비 출입문은 기계식 잠금으로 전환된다. 예비 열쇠는 보안실 데스크 옆에 있다.\n\n발전 구역 점검 전 창고의 예비 퓨즈와 밀봉 연료통을 확보할 것. 중앙 배전반에서 진입로를 확인하고, 발전기실 제어함에서 비상 전원을 가동한다.\n\n마지막 인계: B-3 통로에서 반복되는 금속음을 들었다. 장비를 멈춰도 계속되었다."}
- {"id": "security_shift", "title": "야간 출입 기록", "map_id": "central", "anchor": "security_shift", "body": "마지막 정상 근무: 통제팀 네 명, 시설 정비 기사 한 명. B-3의 원격 폐쇄 점검은 정비 기사에게 배정되었다. 인계 절차의 마지막 칸에는 무전 응답 확인이 필요하다고 적혀 있다.\n\n사고 후 같은 출입 번호가 서로 다른 복도에 기록되었다. 경보 당시 도어 센서는 이미 통신을 잃었다. 기록만으로 사람의 위치를 단정하지 말 것."}
- {"id": "fuse_label", "title": "퓨즈 교체 표찰", "map_id": "power", "anchor": "fuse", "body": "비상 발전기 명판 / 출력 제한 6A\n\n냉각 보호 2A, 연구 회선 3A, 정비 승강 부하 4A. 냉각 보호가 끊기면 시동할 수 없다. 정비 승강 부하는 지하 승강기의 별도 릴레이와 다른 회선이다.\n\n장시간 정지한 연료 라인은 공기가 찬다. 연료 보관실 압력 배출기로 공기를 빼고, 전기 제어실의 부하를 나눈 뒤 발전기에서 절연을 검증할 것. 퓨즈와 밀봉 연료는 시동이 승인될 때만 투입된다."}
- {"id": "shutdown_order", "title": "통제팀 전원 격리 기록", "map_id": "power", "anchor": "shutdown_order", "body": "보호 차단기가 떨어진 뒤 통제팀은 B-3 회선을 수동으로 격리했다. 정비 기사의 무전은 격리 명령 뒤에도 응답을 요청하고 있었다.\n\n전력 상실은 첫 대응이었다. 신호가 사라진 원인은 확인하지 못했다. 비상 발전기 재시동 시 분리된 연구 회선이 다시 살아날 수 있다."}
- {"id": "lab_schedule", "title": "독립 수신 점검 기록", "map_id": "research", "anchor": "lab_schedule", "body": "연구 회선 / 독립 시험 기록\n\n시설 방송은 지금 응답하는 사람처럼 안내한다. 그러나 이 점검지는 별도 전원의 수신기에 봉인된 파형이다. 현장 시험에서는 새 표식을 보낸 뒤 응답에 그 표식이 포함되는지 대조한다. 시설 시계는 정전 때 보정되었으므로 시간 숫자만으로 판단하지 말 것.\n\n통전 시험: 새 표식 이후에도 봉인된 이전 호출의 파형이 그대로 반복되었다. 격리 시험: 주회선 전압이 0V인데 별도 전원 수신기에 같은 호출이 남았다. 어느 시험이든 지금의 실제 전압과 수신 반응을 확인해야 한다.\n\n자료실 정면 자동문은 통전 중 열리고 밝다. 회선 격리 시에는 서쪽 정비문을 수동으로 이용한다. 두 방법 모두 같은 원본을 보존하며 안쪽 비상 손잡이는 사용할 수 있다."}
- {"id": "lab_warning", "title": "아직 말하지 않은 문장", "map_id": "research", "anchor": "lab_warning", "body": "관찰 로그: 연구원이 다음 질문을 준비하는 동안 수신기는 그 문장을 먼저 재생했다. 녹음 장치와 무전기는 서로 연결되지 않았다.\n\n실험 담당자는 장치의 오류라 기록했다. 다음 날 같은 문장의 억양과 숨소리까지 일치했다. 이 기록은 독립된 증거로 보관한다."}
- {"id": "reversal_log", "title": "역전된 수신 시각", "map_id": "research", "anchor": "reversal_log", "body": "시설 시계는 정전 당시 11초 보정되었다. 이 시계만으로는 발신과 수신의 순서를 확정할 수 없다.\n\n독립 시계 대조: 수신 02:16:08, 발신 02:16:19. 시설 시계와 별도로 비교해도 수신이 11초 먼저다.\n\n격리 회선에서 반복되는 신호는 통제팀의 실제 호출과 구분해야 한다. 검증 원본은 자료실 기록 드라이브에 있으며 이 로그와 함께 외부로 전송할 수 있다."}
- {"id": "experiment_report", "title": "생체 관측 보고", "map_id": "research", "anchor": "experiment", "body": "생체 관측 보고 / 마지막 정상 세션\n\n전파 지연을 재던 회선에서 연구원의 동작과 닮은 전류가 반복되었다. 접점의 반응은 연구원이 관측 의자에서 일어난 뒤에도 계속됐다.\n\n연구 회선을 분리한 뒤 복도에서 같은 주기의 금속음이 들렸다. 관측 장치와 복도의 형체 사이의 관계는 확인하지 못했다."}
- {"id": "log_basement", "title": "도면 밖의 B-3", "map_id": "research", "anchor": "log_basement", "body": "공개 도면의 마지막 층 아래에 B-3 격납실이 있다. 지하 승강기는 별도 릴레이와 냉각 회로를 사용한다.\n\n의료동에 분리된 릴레이 코일을 보관했다. 원본 기록 장치의 인계함에 동봉된 의료 출입 카드로 이동하고, 중앙 승강기 패널에서 회로를 복구하라."}
- {"id": "staff_relay", "title": "직원실 릴레이 메모", "map_id": "medical", "anchor": "staff_relay", "body": "승강기 회로 / 분리한 출력선\n\nR 표식은 릴레이 코일을 구동하는 전원선이다. L 표식은 릴레이 뒤에서 승강 모터를 움직인다. C 표식은 냉각 감지기의 보호 신호이며 동력선이 아니다.\n\n단자의 용도는 중앙 패널에 새겨져 있다. 같은 출력선을 두 입력에 연결하면 단락한다. 코일은 약품 보관실에서 회수해 한 번만 설치하며, 잘못 연결한 선은 검전 뒤 다시 바꿀 수 있다."}
- {"id": "patient_zero", "title": "격리 관찰 기록", "map_id": "medical", "anchor": "patient_zero", "body": "격리 관찰 기록 / 원본 봉인\n\n마지막 연구원이 나간 뒤에도 생체 관측 접점이 반응했다. 무전기가 목소리를 재생하면 복도의 금속음이 가까워졌고, 송신을 멈추면 한동안 위치가 바뀌지 않았다.\n\n관찰 시각은 연구동의 독립 시계와 대조할 수 있도록 보존한다. 사람이 응답한 것으로 처리하지 말 것."}
- {"id": "player_record", "title": "자신의 서명", "map_id": "medical", "anchor": "player_record", "body": "야간 건강 점검 / 시설 정비 기사\n\nB-3 원격 폐쇄 회선 점검 인계란에 내 서명이 있다. 점검표 마지막 항목은 «무전 응답 후 통제팀에 회선 인계». 완료 칸은 비어 있다.\n\n마지막 수신 장소는 로비 통로. 격리 명령 직후에도 통제실에 응답을 요청한 사람은 나였다. 무전은 거기서 끊겼다. 그 뒤의 여섯 시간은 기억나지 않는다."}
- {"id": "valve_order", "title": "냉각 회로 우회 표", "map_id": "basement", "anchor": "valve_order", "body": "냉각 회로 / 계기 점검표\n\n주 열교환기가 찌그러져 공급 압력이 높다. 보조 열교환기는 아직 손상되지 않았다. A는 공급 분기, B는 복귀 분기다. 나가는 물만 열어서는 순환하지 않는다.\n\n펌프 계기에서 공급과 복귀가 각각 40–60kPa, 두 압력의 차이가 8kPa 이하인지 확인한다. 복귀 미세조절은 저항을 바꾸며 펌프 단계는 양쪽 압력을 함께 높인다. 정상 계기가 나오면 순환 검증으로 안전 잠금을 해제한다."}
- {"id": "core_shutdown", "title": "핵심 차단 절차", "map_id": "basement", "anchor": "core_shutdown", "body": "핵심 전원을 차단하면 반복 신호와 관측 장치의 활동은 멎는다. 비상 출구의 기계식 개방은 별도 회로로 유지된다.\n\n실험 원본은 차단과 함께 소실된다. 외부에 증거를 남기려면 연구 로그 세 종류와 기록 드라이브를 먼저 전송해야 한다. 핵심 키는 옆 제어함에 있다."}
- {"id": "transmission_protocol", "title": "외부 전송 절차", "map_id": "final", "anchor": "transmission_protocol", "body": "외부 전송 절차\n\n출구로 전력을 우회하면 핵심 회선이 켜진 채 시설을 떠날 수 있다. 핵심 차단은 반복 신호를 멈추지만 실험 원본도 지운다. 수동 출구는 차단 후에도 개방된다.\n\n외부 검증에 필요한 자료: «아직 말하지 않은 문장», «역전된 수신 시각», «격리 관찰 기록», 기록 드라이브. 수신 확인을 받은 뒤 핵심 회로를 차단한다."}

## Dialogues
{"version": 1, "dialogues": [{"id": "power_panel", "title": "분리된 연구 회선", "lines": [{"speaker": "정비 기사", "kind": "독백", "text": "비상 전원은 별도다. 정비 열쇠로 제어함을 열고 연료와 퓨즈를 넣으면 된다."}, {"speaker": "정비 기사", "kind": "독백", "text": "통제팀은 무엇을 막으려고 회선을 분리했을까. 발전기실부터 확인하자."}]}, {"id": "research_response", "title": "반복되는 응답", "lines": [{"speaker": "시설 방송", "kind": "방송", "text": "관찰 세션을 계속하십시오. 관찰 세션을… 계속하십시오."}, {"speaker": "정비 기사", "kind": "독백", "text": "누가 지금 대답하는 걸까. 독립 기록과 실제 회선 반응을 비교해 보자."}]}, {"id": "lift_ready", "title": "지하 회로 복구", "lines": [{"speaker": "정비 기사", "kind": "독백", "text": "냉각, 릴레이, 승강. 회로가 안정됐다. 이제 승강기에서 B-3로 내려갈 수 있다."}]}, {"id": "fuel_hint", "title": "예비 연료 위치", "lines": [{"speaker": "정비 기사", "kind": "독백", "text": "이 보관실의 연료는 쓸 수 없다. 중앙 창고의 밀봉 연료통을 쓰자."}]}]}

## Actions
{"version": 1, "actions": [{"id": "generator", "map_id": "power", "anchor": "generator", "label": "비상 발전기 제어함", "kind": "generator"}, {"id": "power_panel", "map_id": "power", "anchor": "power_panel", "label": "연구 회선 배전반", "kind": "dialogue", "dialogue": "power_panel"}, {"id": "fuel_hint", "map_id": "power", "anchor": "fuel", "label": "격리된 연료 보관실", "kind": "dialogue", "dialogue": "fuel_hint"}, {"id": "research_response", "map_id": "research", "anchor": "observation", "label": "관찰실 방송 응답", "kind": "dialogue", "dialogue": "research_response"}, {"id": "research_terminal", "map_id": "research", "anchor": "terminal", "label": "독립 수신기 / 현장 검증 단말", "kind": "terminal"}, {"id": "lift_panel", "map_id": "central", "anchor": "lift_panel", "label": "지하 승강기 회로 패널", "kind": "lift"}, {"id": "valve_a", "map_id": "basement", "anchor": "valve_a", "label": "A 냉각 우회 밸브", "kind": "valve"}, {"id": "valve_b", "map_id": "basement", "anchor": "valve_b", "label": "B 복귀 회선 밸브", "kind": "valve"}, {"id": "core_console", "map_id": "final", "anchor": "core_console", "label": "마지막 신호 제어 콘솔", "kind": "core"}, {"id": "escape_panel", "map_id": "final", "anchor": "escape_panel", "label": "비상 탈출 회로", "kind": "core"}, {"id": "generator_vent", "map_id": "power", "anchor": "generator_vent", "label": "연료 라인 압력 배출기", "kind": "vent"}, {"id": "generator_loads", "map_id": "power", "anchor": "generator_loads", "label": "비상 회선 부하 배전반", "kind": "loads"}, {"id": "coolant_pump", "map_id": "basement", "anchor": "coolant_pump", "label": "냉각소 펌프와 차압 계기", "kind": "pump"}, {"id": "research_mode_panel", "map_id": "research", "anchor": "research_mode_panel", "label": "연구 회선 / 접근 경로 선택", "kind": "research"}, {"id": "research_archive_unit", "map_id": "research", "anchor": "archive_drive", "label": "원본 기록 장치 / 인계함", "kind": "research"}, {"id": "research_broadcast_observation", "map_id": "research", "anchor": "research_broadcast_observation", "label": "관찰실 지정 방송기", "kind": "research"}, {"id": "research_broadcast_server", "map_id": "research", "anchor": "research_broadcast_server", "label": "서버실 지정 방송기", "kind": "research"}], "pickups": [{"id": "archive_drive_pickup", "map_id": "research", "anchor": "archive_drive", "item_id": "archive_drive", "label": "검증 기록 드라이브", "count": 1, "acquisition": "research_extraction"}, {"id": "medical_card_pickup", "map_id": "research", "anchor": "medical_card", "item_id": "medical_card", "label": "의료동 출입 카드", "count": 1, "acquisition": "research_extraction"}, {"id": "relay_coil_pickup", "map_id": "medical", "anchor": "relay_coil", "item_id": "relay_coil", "label": "분리된 승강기 릴레이 코일", "count": 1}, {"id": "core_key_pickup", "map_id": "basement", "anchor": "core_key", "item_id": "core_key", "label": "핵심 제어 열쇠", "count": 1}], "door_requirements": {}}

## Maps (rooms)
### central: 중앙 구역 / 지하 1층 size=[3600, 2400]
rooms: security=보안실, lounge=휴게실, administration=관리실, storage=창고, lobby=로비, elevator=승강기실
keys: ['id', 'name', 'size', 'spawn', 'rooms', 'walls', 'props', 'lights', 'landmarks', 'layout_revision', 'fixture_bindings', 'circulation', 'authored_loops']
### power: 발전 구역 size=[2820, 2020]
rooms: generator_room=발전기실, fuel_storage=연료 보관실, electrical_control=전기 제어실, maintenance=정비실, distribution=배전반
keys: ['schema_version', 'layout_revision', 'id', 'name', 'size', 'spawn', 'rooms', 'walls', 'props', 'lights', 'landmarks', 'circulation', 'fixture_bindings', 'authored_loops']
### research: 연구동 size=[2820, 2020]
rooms: laboratory=연구실, observation=관찰실, server_room=서버실, experiment=실험실, archive=자료실, secure_lab=보안 연구실
keys: ['schema_version', 'layout_revision', 'id', 'name', 'size', 'spawn', 'rooms', 'walls', 'props', 'lights', 'landmarks', 'circulation', 'fixture_bindings', 'authored_loops', 'research_routes']
### medical: 의료동 size=[2820, 2020]
rooms: examination=진료실, operating_room=수술실, medicine_storage=약품 보관실, isolation=격리실, staff_room=직원실, patient_records=환자 기록 보관실
keys: ['schema_version', 'layout_revision', 'id', 'name', 'size', 'spawn', 'rooms', 'walls', 'props', 'lights', 'landmarks', 'circulation', 'fixture_bindings', 'authored_loops']
### basement: 지하 구역 size=[2820, 2020]
rooms: lift_landing=승강장, service_tunnel=정비 통로, coolant_station=냉각소, relay_room=릴레이실, containment=격납실
keys: ['schema_version', 'layout_revision', 'id', 'name', 'size', 'spawn', 'rooms', 'walls', 'props', 'lights', 'landmarks', 'circulation', 'fixture_bindings', 'authored_loops']
### final: 최종 구역 size=[2820, 2020]
rooms: core_antechamber=핵심 전실, signal_core=신호 핵심, escape_lock=비상 출구
keys: ['schema_version', 'layout_revision', 'id', 'name', 'size', 'spawn', 'rooms', 'walls', 'props', 'lights', 'landmarks', 'circulation', 'fixture_bindings', 'authored_loops']

## Prologue
{"version": 1, "map_id": "central", "interaction_radius": 120, "points": [{"id": "radio", "label": "떨어진 무전기", "position": [1690, 1800], "kind": "radio", "message": "무전기에는 잡음과 내 호출 번호만 남았다. 통제팀의 응답이 없다. 로비 안내 데스크의 메모를 확인하자."}, {"id": "memo", "label": "비상 전력 안내 메모", "position": [1790, 1980], "kind": "memo", "message": "비상 전력 안내\n주 전원 차단 시 출구와 승강기는 잠깁니다. 창고 비상 배전반의 도면에서 정비 진입로를 확인하십시오."}, {"id": "terminal", "label": "꺼진 안내 단말기", "position": [1725, 2330], "kind": "terminal", "message": "단말기의 전원이 꺼져 있다. 출구 안내도도 통신 장치도 작동하지 않는다."}, {"id": "exit_door", "label": "승강기 출입문", "position": [2760, 1680], "kind": "door", "message": "문이 열리지 않는다. 전력이 공급되지 않고 있다. 이곳을 나가려면 먼저 비상 전력을 복구해야 한다."}, {"id": "distribution", "label": "창고 비상 배전반", "position": [545, 1600], "kind": "distribution", "message": "발전 구역으로 이어지는 정비 진입로다. 보안실의 정비 열쇠, 창고의 퓨즈와 밀봉 연료를 챙겨 승강기실 정비 출입문으로 가자."}]}
