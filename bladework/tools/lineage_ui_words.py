"""Fewer words in the windows of Line Age: what is told twice on one screen, how-to sentences and formulas away from where nobody reads them. What stays: prices, amounts, conditions, warnings, anything that cannot be undone.
Patches for build_arcania.py, after those of lineage_ui_js.py."""
M, R, E, A, Q = "scripts/menu.js", "scripts/rank.js", "scripts/enhance.js", "scripts/artifact.js", "scripts/qmenu.js"
WORDS = [
    # home: gold and level stand in the line of chips; nothing that is zero
    (M, "${rkBlock ? rkBlock + \"§r\\n\" : \"\"}${rkLine}\\n경험치  ${d.xp ?? 0} / ${xpNeed(d.lv)}\\n골드  ${d.gold}\\n진행 중 임무  ${quests}개  ·  파티  ${party?.name ?? \"없음\"}\\n사용 가능 포인트  ${d.pts}  ·  방어력  ${(() => { try { return defenseOf(p).total; } catch { return 0; } })()}`",
        "${rkBlock ? rkBlock + \"§r\\n\\n\" : `${rkLine}\\n\\n`}경험치  §f${d.xp ?? 0} / ${xpNeed(d.lv)}§r\\n방어력  §f${(() => { try { return defenseOf(p).total; } catch { return 0; } })()}§r${d.pts ? `\\n남은 포인트  §f${d.pts}§r` : \"\"}${quests ? `\\n진행 중 임무  §f${quests}§r` : \"\"}${party?.name ? `\\n파티  §f${party.name}§r` : \"\"}`", 1),
    (M, "\"§7아티팩트 슬롯\\n\\n§7현재 장착한 아티팩트가 없습니다.\\n아티팩트 시스템은 별도 장비 기능으로 연결할 수 있도록 슬롯만 준비했습니다.\"", "\"§7비어 있음\"", 1),
    (M, "`§7${gear.name} 슬롯\\n\\n§7장착된 아이템이 없습니다.\\n배낭에서 장비를 선택해 장착할 수 있습니다.`", "\"§7비어 있음\"", 1),
    (M, "lines = [\"§7\", gear.name, \" 슬롯\\n\\n§l§f\", itemName(it), \"§r\\n\"];", "lines = [];", 1),
    (M, "lines.push(`\\n§7분류  §f${cat}\\n§7수량  §f${it.amount}\\n`);", "lines.push(`§7${cat}\\n\\n`);", 1),
    # one's own numbers: only the one chosen (rank and title have their buttons below)
    (M, "${total}  §7(분배 ${d.stat[s.id]})`", "${total}`", 1),
    (M, "${RB ? `${RB}\\n${TT}\\n\\n` : \"\"}${RKL}\\n§l${s.name}§r ${stat(p, sel)} §7(분배 ${d.stat[sel]} · 직업 +${stat(p, sel) - d.stat[sel]}) · §2남은 포인트 ${d.pts}\\n§7${s.desc}${defTxt(p, sel === \"vit\")}`",
        "§f${s.name} ${stat(p, sel)}§r  §7분배 ${d.stat[sel]} · 직업 +${stat(p, sel) - d.stat[sel]}\\n§7${s.desc.split(\"\\n\")[0]}\\n\\n남은 포인트  §f${d.pts}${sel === \"vit\" ? defTxt(p, true) : \"\"}`", 1),
    (M, "§7(갑옷 ${df.base} · 강화 ${df.enh} · 체력 ${df.vit}) → 같은 레벨 몹 피해 §f-${Math.round(df.red * 100)}%${vitSel ? \"\\n§7체력 5점마다 방어력 +1\" : \"\"}`", "§7· 받는 피해 §f-${Math.round(df.red * 100)}%\\n§7체력 5점마다 방어력 +1`", 1),
    (M, "§7(갑옷 ${df.base} + 강화 ${df.enh}${df.vit ? ` + 체력 ${df.vit}` : \"\"}) §7→ 같은 레벨 몹 피해 §f-", "§7→ 받는 피해 §f-", 1),
    (M, "`§e§l공통§r\\n§7치명타 5% · 1.5배 · 몹 · 환경 피해 1.1배\\n§7방어력: 받는 피해 × (1 − 방어력 / (방어력 + K)) · K = 740 + 2 × 몹 레벨(전투) · 최대 75% · 마법 피해는 방어력 절반`", "`§7치명타 §f5% · 1.5배`", 1),
    (M, "성격(장판 · 지속 · 이동기)에 맞춘 값. 한 번의 실제 피해는 위력 × 그 스킬 안의 타격 배율\";", "성격에 맞춘 값\\n\\n§e§l방어력§r\\n§f받는 피해 × (1 − 방어력 / (방어력 + K)) · K = 740 + 2 × 몹 레벨 · 최대 75% · 마법은 방어력 절반\\n§f몹 · 환경 피해 1.1배\";", 1),
    (M, "\"§7지금 모집 중인 파티가 없습니다.\\n\\n직접 파티를 만들고 모집글을 올려 보세요!\"", "\"\"", 1),
    (M, "\"§7아직 메시지가 없습니다.\\n\\n아래 '메시지 보내기'로 대화를 시작하세요.\"", "\"§7아직 메시지가 없습니다.\"", 1),
    (M, "\"§7열린 채팅방이 없습니다.\\n새로 만들어 보세요!\"", "\"§7열린 채팅방이 없습니다.\"", 1),
    (M, "\"§7이 분류에 퀘스트가 없습니다.\\n\\n게시판(전체)이나 NPC에게서 퀘스트를 받아 보세요.\"", "\"§7이 분류에 퀘스트가 없습니다.\"", 1),
    (M, "\"§7지금 찾아갈 퀘스트 NPC가 없습니다.\\n\\n§7수락할 수 있거나 진행 중인 퀘스트가 생기면 여기에 표시됩니다.\"", "\"§7지금 찾아갈 퀘스트 NPC가 없습니다.\"", 1),
    (M, "\"§7지도에서 저장한 웨이포인트와 길드 장소가 여기에 표시됩니다.\"", "\"§7저장한 웨이포인트가 없습니다.\"", 1),
    # quests
    (M, " · HUD 숨김\" : \"\"}\\n`);", " · HUD 숨김\" : \"\"}\\n`);", 1), (M, "${pr === 0 ? \" §e(HUD 길 안내 대상)\" : \"\"}", "", 1),
    (M, "\n\n§8내용과 보상은 열리면 볼 수 있습니다.", "", 1),
    (Q, "`${col}§l${c.label}§r\\n§f§l${c.title}§r\\n\\n`", "`§7${c.label}\\n\\n`", 1), (Q, "`§e§l지금 할 일§r\\n${c.line || \"§7-\"}\\n`", "`${c.line ? `§f${c.line}\\n` : \"\"}`", 1),
    (Q, "const why = whyOf(q); if (why) L.push(`§7왜 §f${why}\\n`);", "", 1), (Q, "    if (q.type !== \"main\") L.push(\"§8떠나도 실패하지 않습니다 — 언제든 이어서 할 수 있어요.\\n\");\n", "", 1),
    (Q, "§7장 사이에는 자유 활동 — 월드 임무 · 탐험 · 던전으로 공적을 쌓으세요.", "", 1), (Q, " · 공적`);\n", "`);\n", 1),
    (Q, " §f§l${q.title}§r\\n`];", "`];", 1), (Q, "`§7권장 Lv.${q.recLv ?? q.minLv ?? 1}\\n\\n`", "`  §7권장 Lv.${q.recLv ?? q.minLv ?? 1}\\n\\n`", 1), (Q, "`§e§l지금 할 일§r\\n${Q.stepLabel(p, id)}${dist}\\n\\n`", "Q.stepLabel(p, id) ? `§f${Q.stepLabel(p, id)}${dist}\\n\\n` : \"\"", 1),
    (Q, " : \"\\n\\n§8이 줄은 정해진 장소가 없어요.\"}`", " : \"\"}`", 1), (Q, "포기 (다시 발견하면 처음부터)", "포기 (처음부터 다시)", 1),
    # jobs: each skill in its first sentence (all of it stands with the tool: 자세히 보기)
    (M, "`§e${L.ident} §7· 고향 ${L.home}\\n§8${L.story}\\n§7${t.desc}\\n\\n§e§l전용 도구§r\\n§f${tName(J.PATHS[L.base])} · ${tName(t)}\\n\\n§e§l스킬§r\\n`", "`§f${L.ident}\\n§7${KIT.first(t.desc)}\\n\\n`", 1),
    (M, "`§f${s.name} §7(Lv.${s.lv}) ${s.desc}\\n`", "`§f${s.name} §7Lv.${s.lv}\\n§7${KIT.first(s.desc)}\\n\\n`", 2),
    (M, 'import * as RKX', 'import * as RKX', 0),
    # the bag and the shop
    (M, "const lines = [\"§l§f\", itemName(it), \"§r\\n\", `§7${info?.kind ?? CATS.find((c) => c.id === category(it.typeId)).name}\\n`];", "const lines = [`§7${info?.kind ?? CATS.find((c) => c.id === category(it.typeId)).name}${it.amount > 1 ? `  ×${it.amount}` : \"\"}\\n`];", 1),
    (M, "    lines.push(`§6${STARS(r)}§r  §7×${it.amount}\\n`);\n", "", 1),
    (M, "const lines = [\"§l§f\", itemName(it), \"§r\\n\"];\n  if (li)", "const lines = [];\n  if (li)", 1),
    (M, "§6${e.price}G §7(${e.n}개)\\n§7보유 §8${x.owned}개\\n§7내 골드 §6${d.gold}G${canSell(e) ? `\\n\\n§7판매가 §8${sellPrice(e)}G/개` : \"\\n\\n§7이 상품은 판매할 수 없습니다\"}`", "§6${e.price}G${e.n > 1 ? ` §7(${e.n}개)` : \"\"}\\n§7보유 §f${x.owned}개${canSell(e) ? `\\n§7되팔 때 §f${sellPrice(e)}G` : \"\"}`", 1),
    (M, "§7→ 전부 §6${sellPrice(e) * x.owned}G\\n§7내 골드 §6${d.gold}G`", "§7→ 전부 §6${sellPrice(e) * x.owned}G`", 1),
    # the forge
    (E, 'return s + "\\n§8강화는 대장장이에게서\\n";', 'return s + "\\n";', 1),
    (E, "const guide = `§e§l강화석§r\\n§f하급 +1~4 · §a중급 +5~8 · §b상급 +9~12 · §d최상급 +13~15\\n\\n§e§l강화 주문서§r §7(한 번에 1장, 확률 더하기)\\n${SCROLLS.map((s) => `${s.color}${s.name} §f+${s.bonus}%`).join(\"\\n\")}\\n\\n§7몹을 잡으면 떨어지고, 보스는 상급 재료를 줍니다.`;",
        "const guide = `§e강화석§r\\n§7하급  §f+1~4\\n§7중급  §f+5~8\\n§7상급  §f+9~12\\n§7최상급  §f+13~15`;", 1),
    (E, "`§f장비를 선택하면 §b연성소§f가 열립니다.\\n§7단계 색  §f+0   §a+1~4   §b+5~8   §d+9~12   §6+13~15\\n\\n${guide}${histTxt}`", "`${guide}${histTxt}`", 1), (E, "`§7무기나 방어구를 가방에 넣거나 입고 오세요.\\n\\n${guide}${histTxt}`", "`§7무기나 방어구를 가져오세요.`", 1),
    (E, "`§f강화할 때 §e1장§f 써서 성공 확률 §a+${sc.bonus}%`", "`§7성공 확률 §f+${sc.bonus}%`", 1), (E, "`§f강화에 실패해도 §a단계가 떨어지지 않게§f 지켜 줍니다.\\n§7+6 ~ +8 에서만 · 이번 강화에 §f${need}개§7 필요`", "`§7실패해도 단계가 떨어지지 않음\\n§7+6 ~ +8 에서만`", 1),
    (E, "\\n${using ? \"§a지금 사용 중\\n\" : \"\"}\\n${x.get}`", "${using ? \"\\n§a사용 중\" : \"\"}${have ? \"\" : `\\n\\n${x.get}`}`", 1),
    # rank, titles
    (R, "  if (left(\"hunt\")) out.push(\"§7필드 사냥 (오늘 상한까지 공적 정상)\");\n  if (left(\"event\")) out.push(\"§7길 위의 사건 · 새 장소 · 보물 상자도 공적이 됩니다\");\n  if (left(\"gather\")) out.push(\"§7광맥 채집 · 상점 판매도 공적이 됩니다\");\n", "", 1),
    (R, "  s += `\\n\\n§l이번 주 공적§r`;\n  s += wk.length ? \"\\n\" +", "  s += wk.length ? \"\\n\\n§l이번 주 공적§r\\n\" +", 1), (R, " : \"\\n§8아직 없음\";", " : \"\";", 1), (R, " §7(다른 활동을 해 보세요)", "", 1),
    (R, "`§7얻은 칭호 중 하나를 골라 머리 위 이름과 채팅에 붙일 수 있어요.\\n§7지금: ${", "`§7지금: ${", 1), (R, "\"§a지금 쓰는 칭호 — 머리 위 이름과 채팅에 보입니다\"", "\"§a지금 쓰는 칭호\"", 1),
    # artifacts, the pouch
    (A, "\\n§8가방의 유물을 골라 장착`", "`", 1), (A, "§7가방에 있는 유물을 눌러 장착하세요.\\n\\n§8유물은 보스가 떨어뜨리는 조각을 모아 유물 대장장이(왕도) · 별의 상인(하이브즈)에게서 만들거나, 금고 · 대보스에게서 얻습니다.", "§7가방에 있는 유물을 눌러 장착\\n\\n§7얻는 곳\\n§f유물 대장장이(왕도) · 별의 상인(하이브즈) · 금고 · 대보스", 1),
    (A, " §8· 네더의 별 §d${r.stars}\\n\\n§7장착한 유물: ${equipped(p).map((k) => ART[k].name).join(\", \") || \"없음\"}\\n\\n§8발동형 유물은 「유물 결정」을 써서 발동합니다 (웅크리고 쓰면 이 화면).`", "`", 1), (A, "`\\n§7쿨타임 §f${e.cd}초`", "`\\n§7쿨타임 §f${e.cd}초\\n§7「유물 결정」을 쓰면 발동`", 1),
    (A, "§7네더의 별은 힘을 직접 사지 않습니다. 유물 제작 · 정제 · 조각 교환 · 꾸미기에만 씁니다.", "§7유물 제작 · 정제 · 조각 교환 · 꾸미기에 씁니다.", 1),
    ("scripts/pouch.js", "\\n§8몹 · 보스 재료를 주우면 여기로 모입니다", "", 1), ("scripts/pouch.js", "`§7재료 §f${list.length}종 · ${total}개 §8(판매가 합 §6${value}G§8)\\n§7자동 넣기", "`§7판매가 합 §f${value}G\\n§7자동 넣기", 1), ("scripts/pouch.js", "\\n\\n§8상점 · 퀘스트 납품 · 유물 제작은 주머니 재료를 그대로 씁니다.", "", 1),
    # the rest
    ("scripts/explore.js", "   §7해결한 필드 사건 §f${d.n.ev ?? 0}건\\n\\n§8명소의 표석을 누르면 둘레의 보물 자리가 지도에 표시됩니다.`", "   §7필드 사건 §f${d.n.ev ?? 0}건`", 1), ("scripts/explore.js", "goals.map((g) => `${g.name} ${g.dist}m`).join(\" · \")", "goals[0].name} ${goals[0].dist}m`.concat(goals.length > 1 ? ` 외 ${goals.length - 1}곳` : \"\")", 0),
    ("scripts/story.js", "§7장을 끝내거나 잃어버린 기억을 되찾으면 여기에 한 장씩 쌓입니다.", "§7장을 끝내면 한 장씩 쌓입니다.", 1),
    ("scripts/vchest.js", "`§7어디서든 여는 나만의 창고 · 한 쪽 ${SLOTS}칸\\n§f열린 쪽:", "`§f열린 쪽:", 1), ("scripts/vchest.js", "\\n§7상자를 열면 눈앞에 나타납니다. 누르면 보통 상자처럼 넣고 뺄 수 있고, 몇 칸 멀어지면 자동으로 저장됩니다.`", "\\n§7몇 칸 멀어지면 자동 저장`", 1),
]
WORDS = [w for w in WORDS if w[3] and w[1] != w[2]]
