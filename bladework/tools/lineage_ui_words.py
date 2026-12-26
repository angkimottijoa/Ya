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
    # the journal tells all there is: arcania/add/bp/scripts/journal.js
    (Q, 'import { ICON } from "./itemdb.js";\n', 'import { ICON } from "./itemdb.js";\nimport * as TELL from "./journal.js";\n', 1), (Q, "scr.body(cardBody(p, c, CAT));", "scr.body(TELL.cardWords(p, c));", 1), (Q, "scr.body(body(p, sel));", "scr.body(TELL.questWords(p, sel));", 1),
    ("scripts/qengine.js", "tree: questTree, journal: openJournal,", "tree: questTree, stepIndex: (p, id) => Q2(p).a[id]?.s ?? 0, journal: openJournal,", 1),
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
# How far one is = name (now/needed), and what a window is about first, in large letters (KEY, see uikit.js)
K = "\\u0002"
WORDS += [
    (R, "  const l1 = `${g.col}§l[${g.name}]§r  §f공적 §6${fmtN(g.merit)}${nx ? ` §7/ ${fmtN(nx.need)}  §e▶ 다음: ${TIERS[nx.tier].col}${nx.name}` : \"  §6최고 모험 등급\"}`;", "  const l1 = `" + K + "§f${nx ? `${nx.name} (${fmtN(g.merit)}/${fmtN(nx.need)})` : `${g.name} §7공적 ${fmtN(g.merit)}`}`;", 1),
    (R, "`${T.col}[${T.name}]§r §f${fmtN(m)}${need !== null && Number.isFinite(need) ? `§7/${fmtN(need)}` : \"\"}`", "need !== null && Number.isFinite(need) ? `${TIERS[t + 1].col}${TIERS[t + 1].name}§r §f(${fmtN(m)}/${fmtN(need)})` : `${T.col}${T.name}§r §f${fmtN(m)}`", 1),
    (R, "`${g.col}§l${g.name}§r §7(${g.tier}/${MAX_TIER})\\n§f공적 §6${fmtN(g.merit)}${nx ? ` §7/ ${fmtN(nx.need)}` : \"\"}\\n${bar(f)}`", "`" + K + "§f${nx ? `${nx.name} (${fmtN(g.merit)}/${fmtN(nx.need)})` : `${g.name} §7공적 ${fmtN(g.merit)}`}\\n${bar(f)}`", 1),
    (R, "  if (nx) s += `\\n§7다음: ${TIERS[nx.tier].col}${nx.name}${nx.meritOk ? \"\" : ` §7(공적 ${fmtN(nx.left)} 더)`}`;\n", "", 1),
    (R, "§l작위 혜택§r", "§l${g.name} 혜택§r", 1), (R, "`\\n§7다음 작위: 체력 +", "`\\n\\n§l${nx.name} 혜택§r\\n§7체력 +", 1),
    (R, "${T.name}§r\\n§7공적 ${fmtN(needOf(i))}${T.flag", "${T.name}§r\\n§7${i === t + 1 ? `(${fmtN(get(p).merit)}/${fmtN(needOf(i))})` : `공적 ${fmtN(needOf(i))}`}${T.flag", 1), (R, "`${T.col}§l${T.name}§r\\n§7필요 공적", "`" + K + "§f${T.name}\\n§7필요 공적", 1),
    (R, "${g.next.name}§r 작위까지`", "${g.next.name}§r`", 1),
    (M, "경험치  §f${d.xp ?? 0} / ${xpNeed(d.lv)}§r", "§l§fLv.${d.lv + 1} (${(d.xp ?? 0).toLocaleString()}/${xpNeed(d.lv).toLocaleString()})§r", 1),
    (M, "`§f${s.name} ${stat(p, sel)}§r  §7분배", "`" + K + "§f${s.name} ${stat(p, sel)}\\n§7분배", 1),
    (M, "`§7${c.cur}/${c.need} · ${Math.floor((c.cur / Math.max(1, c.need)) * 100)}%`", "`§7${Math.floor((c.cur / Math.max(1, c.need)) * 100)}%`", 1), (M, "`\\n${bar(c.cur, c.need)} §f${c.cur}/${c.need}\\n\\n`", "`\\n${bar(c.cur, c.need)}\\n\\n`", 1),
    (M, "§7목록 ${page + 1}/${pages} 쪽`", "§7목록 ${page + 1}/${pages}`", 1),
    (M, "`§f${n.t.name} §7- ${n.ok ? \"§a가능\" : n.why}`", "`§f${n.t.name} §7(${n.ok ? \"가능\" : n.why.startsWith(\"Lv\") ? `Lv.${d.lv}/${n.t.lv}` : n.why})`", 1), (M, "§7Lv.${J.PATHS[L.awaken].lv} 각성: ${J.PATHS[L.awaken].name}`", "§f${J.PATHS[L.awaken].name} 각성 §7(Lv.${d.lv}/${J.PATHS[L.awaken].lv})`", 1),
    (M, "`§f${L.ident}\\n§7${KIT.first(t.desc)}", "`" + K + "§f${L.ident}\\n§7${KIT.first(t.desc)}", 1), (M, "`§f${s.name} §7Lv.${s.lv}\\n§7${KIT.first(s.desc)}\\n\\n`", "`§l§f${s.name} §7Lv.${s.lv}§r\\n§7${KIT.first(s.desc)}\\n\\n`", 2),
    (M, "lines.push(`\\n§7공격력\\n§l§f${atkLine(info.atk, it)}§r\\n`)", "lines.push(`" + K + "§7공격력 §f${atkLine(info.atk, it)}§r\\n`)", 1), (M, "lines.push(`\\n§7방어력\\n§l§f${defLine(info.def, it)}§r\\n`)", "lines.push(`" + K + "§7방어력 §f${defLine(info.def, it)}§r\\n`)", 1),
    (M, "§6${e.price}G${e.n > 1", "§f${e.price}G${e.n > 1", 1),
    (E, "`\\n§6§l강화 +${L}§r §7/ ${MAX_ENH}\\n", "`\\n§l강화 (${L}/${MAX_ENH})§r\\n", 1), (E, "`\\n§7다음 +${T}: §f${what} ${fmt(T)} §7· 확률 ${rateOf(T, getFail(it))}% · ${n.stone.name} ${n.count} · ${n.gold}G`", "`\\n\\n§l+${T} 강화§r\\n§7${what} §f${fmt(T)}  §7확률 §f${rateOf(T, getFail(it))}%\\n§7${n.stone.name} §f${n.count}개  ${n.gold}G`", 1),
    (E, "`§7성공 확률 §f+${sc.bonus}%`", "`" + K + "§7성공 확률 §f+${sc.bonus}%`", 1), (E, "`§e강화석§r\\n", "`§l강화석§r\\n", 1),
    (Q, "`${c.line ? `§f${c.line}\\n` : \"\"}`", "`${c.line ? `" + K + "§f${c.line}\\n` : \"\"}`", 1), (Q, "`§f${Q.stepLabel(p, id)}${dist}\\n\\n`", "`" + K + "§f${Q.stepLabel(p, id)}${dist}\\n\\n`", 1),
    (Q, "const prog = c.m ? ` §8${c.n ?? 0}/${c.m}` : \"\";", "const prog = c.m ? ` §8(${Number(c.n ?? 0).toLocaleString()}/${Number(c.m).toLocaleString()})` : \"\";", 1), (Q, "`모험 일지 · 비석 ${nAtt}", "`모험 일지 / 비석 ${nAtt}", 1),
    ("scripts/castle.js", "`§6다음: §f${g.text}`", "`§f${g.text}`", 1), ("scripts/castle.js", "§7${g.rank.title} — 공적 ${g.rank.have}/${g.rank.need}", "§7${g.rank.title} §f(${g.rank.have}/${g.rank.need})", 1),
    ("scripts/qworld.js", " §7(공적 ${cur}/${need})", " §7(${cur}/${need})", 1), ("scripts/qworld.js", "`공적 ${g.have}/${g.need}${sug ? ` §7· 추천: ${sug}` : \"\"}`", "sug || \"메인 이야기 · 월드 임무 · 탐험\"", 1), ("scripts/qworld.js", "`조각 ${a.have}/${a.need} · 네더의 별 ${a.stars}개`", "`네더의 별 ${a.stars}개`", 1),
    ("scripts/qengine.js", "§f§l${g.title}§r\\n§f${String(g.line).split(\"\\n\")[0].slice(0, 30)}${g.m ? ` §7${g.n ?? 0}/${g.m}` : \"\"}${dd", "§f§l${g.title}§r${g.m ? ` §f${g.n ?? 0}/${g.m}` : \"\"}\\n§f${String(g.line).split(\"\\n\")[0].slice(0, 30)}${dd", 1),
    ("scripts/explore.js", "`${REGN[rk] ?? rk}\\n§8${Math.round((100 * r.got) / Math.max(1, r.tot))}% · ${r.got}/${r.tot}`", "`${REGN[rk] ?? rk} (${r.got}/${r.tot})`", 1),
    (M, "    lines.push(\"\\n§e§l스킬§r\\n\");\n", "", 1), (M, "lines.push(`§f${KT[s.key]} §l${s.name.split(\"·\").pop().trim()}§r §7대기", "lines.push(`\\n§l§f${KT[s.key]} ${s.name.split(\"·\").pop().trim()}§r\\n§7대기", 1),
    (M, "lines.push(`\\n§e§l${J.PATHS[path]?.name ?? \"\"} 스킬§r\\n`);", "", 1), (M, "lines.push(`§f${KT[s.key] ?? \"\"} §l${s.name}§r §7Lv.${s.lv} · 대기", "lines.push(`\\n§l§f${KT[s.key] ?? \"\"} ${s.name} §7Lv.${s.lv}§r\\n§7대기", 1),
    ("scripts/ui.js", 'add(this.sel.doll ? "[S][P]" : "[S]", this.sel, null)', 'add((this.sel.doll ? "[S][P]" : "[S]") + KIT.long(this.sel.text), this.sel, null)', 1),
    (Q, "`${col}${c.label}${tag}\\n§f${c.title}${prog}`", "`${col}${c.label}${prog.replace(\"§8\", \"\")}${tag}\\n§f${c.title}`", 1),
    # what an arrow or a bracket used to say
    (R, '${i === t ? "▶ " : ""}', "", 1), (R, "`공적 ${fmtN(needOf(i))}`}${T.flag", "i === t ? \"지금 등급\" : `공적 ${fmtN(needOf(i))}`}${T.flag", 1), (R, "`${p.name} ${perk(p, \"title\")}`", "TIERS[t].name", 1),
    (R, '(x.id === eq ? "§d▶ " : "§f")', '"§f"', 1), (R, "」§r\\n§7${x.desc}`", "」§r\\n§7${x.id === eq ? \"쓰는 중 · \" : \"\"}${x.desc}`", 1), (R, "out.push(`§c던전§7: ", "out.push(`§7던전: ", 1),
    (M, '`${active ? "§d▶ " : ""}${marks}', "`${marks}", 1), (M, "\\n§7${x.sub ?? \"\"} · ${dist", "\\n§7${active ? \"안내 중 · \" : \"\"}${x.sub ?? \"\"} · ${dist", 1),
    (M, 'lore.join("\\n")', '(fmtd ? KIT.unwrap(lore) : lore).join("\\n")', 1),
    (M, "§r\\n§7${own && own.id !== p.id ? `주인: ${own.name}` : LINES[id].ident}`", "§r${own && own.id !== p.id ? `\\n§7${own.name}` : \"\"}`", 1), (Q, 'c.primary ? " §e★추적" : ', "", 1),
    ("scripts/explore.js", '${goals.map((g) => `${g.name} ${g.dist}m`).join(" · ")}', '${goals.slice(0, 2).map((g) => `${g.name} ${g.dist}m`).join(" · ")}', 1),
    # the words of the quest beside the game
    ("scripts/hud.js", "return rt(\"quest:\", mark, wrapHud(txt) + QHINT);", "return rt(\"quest:\", mark, wrapHud(KIT.tally(txt)) + QHINT);", 1), ("scripts/hud.js", 'import { data, xpNeed,', 'import * as KIT from "./uikit.js";\nimport { data, xpNeed,', 1),
]
WORDS += [
    # the forge's bar held up to nine purses, and what did not fit was cut off on a telephone: here the one stone this step takes, the guard and the gold; how many there are of each kind stands in the list's own words
    (E, "  STONES.forEach((st, i) => scr.chip(STONE_TEX(i), `${countItem(p, st.id)}`));\n  SCROLLS.forEach((sc, i) => scr.chip(SCROLL_TEX(i), `${countItem(p, sc.id)}`));\n", "  if (L < MAX_ENH) { const i = tierOf(L + 1); scr.chip(STONE_TEX(i), `${countItem(p, STONES[i].id)}`); }\n", 1),
    (E, "  STONES.forEach((st, i) => (countItem(p, st.id) || !i) && scr.chip(`textures/items/rpg/enh_stone_${i + 1}`, `${countItem(p, st.id)}`));\n  SCROLLS.forEach((sc, i) => countItem(p, sc.id) && scr.chip(`textures/items/rpg/enh_scroll_${i + 1}`, `${countItem(p, sc.id)}`));\n", "", 1),
    (E, "`§l강화석§r\\n§7하급  §f+1~4\\n§7중급  §f+5~8\\n§7상급  §f+9~12\\n§7최상급  §f+13~15`;", "`§l강화석§r\\n${[\"하급\", \"중급\", \"상급\", \"최상급\"].map((n, i) => `§7${n}  §f+${[\"1~4\", \"5~8\", \"9~12\", \"13~15\"][i]}  §7${countItem(p, STONES[i].id)}개`).join(\"\\n\")}\\n\\n§l주문서§r\\n${SCROLLS.map((s) => `§7${s.name.replace(\" 강화 주문서\", \"\")}  §f+${s.bonus}%  §7${countItem(p, s.id)}개`).join(\"\\n\")}`;", 1),
    (M, "`MP ${Math.floor(d.mp ?? maxMp(p))}/${maxMp(p)}`", "`${Math.floor(d.mp ?? maxMp(p))}/${maxMp(p)}`", 1),
]
WORDS = [w for w in WORDS if w[3] and w[1] != w[2]]
