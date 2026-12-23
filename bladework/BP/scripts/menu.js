import { ActionFormData } from "@minecraft/server-ui";
import { CLASSES } from "./moves.js";
import { classify } from "./weapons.js";
import { getState, saveSetting } from "./state.js";
import { sfx } from "./util.js";
import { release } from "./living.js";

const onOff = v => ({ translate: v ? "bw.ui.on" : "bw.ui.off" });
const tr = (key, ...withParts) => withParts.length ? { translate: key, with: { rawtext: withParts } } : { translate: key };

export function toggleMode(player) {
  const st = getState(player);
  saveSetting(player, st, "mode", !st.mode);
  st.cur = null; st.guarding = false;
  if (!st.mode) release(player, st);
  try { player.sendMessage({ translate: st.mode ? "bw.msg.mode_on" : "bw.msg.mode_off" }); } catch { /* ignore */ }
  sfx(player, "random.orb", 0.6, st.mode ? 1.4 : 0.8);
}

function show(form, player, handler) {
  form.show(player).then(r => { if (!r.canceled) handler(r.selection); }).catch(() => { /* player left */ });
}

export function openMenu(player) {
  const st = getState(player);
  const form = new ActionFormData().title(tr("bw.ui.title")).body(tr("bw.ui.body"))
    .button(tr("bw.ui.mode", onOff(st.mode)))
    .button(tr("bw.ui.hud", tr("bw.ui.hud" + st.hud)))
    .button(tr("bw.ui.dodge", tr("bw.ui.dodge" + st.dodge)))
    .button(tr("bw.ui.cam", tr("bw.ui.cam" + st.cam)))
    .button(tr("bw.ui.just", onOff(st.just)))
    .button(tr("bw.ui.fx", tr("bw.ui.fx" + st.fx)))
    .button(tr("bw.ui.free", onOff(st.free)))
    .button(tr("bw.ui.stroke", tr("bw.ui.stroke" + (st.stroke ?? 0))))
    .button(tr("bw.ui.eft", tr("bw.ui.eft" + (st.eft ?? 0))))
    .button(tr("bw.ui.wdraw", tr("bw.ui.wdraw" + ((st.wdraw ?? 0) % 2))))
    .button(tr("bw.ui.cine", tr("bw.ui.cine" + (st.cine ?? 0))))
    .button(tr("bw.ui.late", onOff(st.late !== false)))
    .button(tr("bw.ui.shk", tr("bw.ui.shk" + (st.shk ?? 0))))
    .button(tr("bw.ui.ember", tr("bw.ui.ember" + (st.ember ?? 0))))
    .button(tr("bw.ui.moves"))
    .button(tr("bw.ui.guide"));
  show(form, player, i => {
    if (i === 0) { toggleMode(player); openMenu(player); }
    else if (i === 1) { saveSetting(player, st, "hud", (st.hud + 1) % 3); openMenu(player); }
    else if (i === 2) { saveSetting(player, st, "dodge", (st.dodge + 1) % 3); openMenu(player); }
    else if (i === 3) { saveSetting(player, st, "cam", (st.cam + 1) % 3); openMenu(player); }
    else if (i === 4) { saveSetting(player, st, "just", !st.just); openMenu(player); }
    else if (i === 5) { saveSetting(player, st, "fx", (st.fx + 1) % 3); openMenu(player); }
    else if (i === 6) { saveSetting(player, st, "free", !st.free); openMenu(player); }
    else if (i === 7) { saveSetting(player, st, "stroke", ((st.stroke ?? 0) + 1) % 4); openMenu(player); }
    else if (i === 8) { saveSetting(player, st, "eft", ((st.eft ?? 0) + 1) % 3); openMenu(player); }
    else if (i === 9) { saveSetting(player, st, "wdraw", ((st.wdraw ?? 0) + 1) % 2); openMenu(player); }
    else if (i === 10) { saveSetting(player, st, "cine", ((st.cine ?? 0) + 1) % 3); openMenu(player); }
    else if (i === 11) { saveSetting(player, st, "late", st.late === false); openMenu(player); }
    else if (i === 12) { saveSetting(player, st, "shk", ((st.shk ?? 0) + 1) % 3); openMenu(player); }
    else if (i === 13) { saveSetting(player, st, "ember", ((st.ember ?? 0) + 1) % 3); openMenu(player); }
    else if (i === 14) openMoves(player);
    else openGuide(player);
  });
}

function openMoves(player) {
  const w = classify(player);
  const body = [];
  if (!w) body.push(tr("bw.ui.noweapon"));
  else {
    const cls = CLASSES[w.cls];
    body.push({ text: "§l§6" }, tr("bw.class." + w.cls), { text: "§r\n§n" }, tr("bw.trait." + w.cls), { text: "§r\n\n" });
    if (w.shield) body.push({ text: "§t" }, tr("bw.trait.shield"), { text: "§r\n\n" });
    if (!cls.combo.length) body.push({ text: "§t" }, tr("bw.skill.bow"), { text: "§r - " }, tr("bw.skilldesc.bow"));
    else body.push(
      tr("bw.ui.m.combo", { text: String(cls.combo.length) }), { text: "\n" },
      tr("bw.ui.m.dash"), { text: "\n" }, tr("bw.ui.m.air"), { text: "\n\n" },
      tr("bw.ui.m.skill", { text: `${cls.cost}%` }), { text: "\n§t" }, tr("bw.skill." + w.cls), { text: "§r - " },
      tr("bw.skilldesc." + w.cls));
  }
  show(new ActionFormData().title(tr("bw.ui.moves")).body({ rawtext: body }).button(tr("bw.ui.back")), player, () => openMenu(player));
}

function openGuide(player) {
  const body = [];
  for (let i = 1; i <= 5; i++) body.push(tr(`bw.ui.g${i}.t`), { text: "\n" }, tr(`bw.ui.g${i}.b`), { text: "\n\n" });
  body.push(tr("bw.ui.g6"));
  show(new ActionFormData().title(tr("bw.ui.guide")).body({ rawtext: body }).button(tr("bw.ui.back")), player, () => openMenu(player));
}
