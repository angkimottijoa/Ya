# Arcania 스킬 모션 · 파티클 · 보스 모션 분석

원본 Line Age(Arcania V12.319)를 읽고, 스킬 136개와 보스 기술은 오프라인 모의 실행으로 숫자를 쟀다(2026-12-15). 게임 안에서 확인한 것은 아니다. 숫자는 JSON 수치와 스크립트 인자로 계산한 **상한 추정**이다.

## 한눈에

| 분야 | 결론 |
|---|---|
| 플레이어 스킬 136개 (A) | 전용 몸동작은 4개뿐이다(월하 일섬 · 천룡추 = 발도 `iai_*`, 사신 강하 · 천쇄 = `gear_*`). 127개가 공용 클립 10개를 돌려 쓰고, 71개는 "짧은 클립 1개 + 파티클"이며 몸이 움직이지 않는다. |
| 파티클 830개 (B) | 610개가 MagicSpells 이식분 `mss_*`이고 무기 12종에서만 쓰인다. 스킬 1회에 동시 입자가 14만~23만 개까지 나온다(쉐도어 우클릭 약 20만, 천룡추 약 47만). iPad 프레임 저하의 1순위다. |
| 효과 엔티티 `rpg:fx` (B) | 스크립트가 엔티티를 만들면 클라이언트가 지오메트리 44종 · 텍스처 244종 중에서 골라 그린다. 상한은 동시 100개다. 바닥 반투명 판(지름 20~26블록)이 겹쳐 그려지는 것이 부담이다. |
| 보스 · 몹 모션 (C) | 던전 보스 37종이 공격 클립 틀 7개를 나눠 쓴다(사람형 23종은 클립이 완전히 같음). 공격마다 예비 동작이 5~9틱뿐이고, 무기 · 턱 · 꼬리는 움직이지 않는다. 기절 · 멈칫 · 페이즈 동작이 없다. |
| 새 엔진과의 어긋남 (C) | v2 보스 10종의 기술 100개 중 40개는 판정이 먼저 들어가고 몸 타격이 3~18틱 늦게 보인다. 클립 틀별 `lead` 표(사람 strike 9 / slam 14, 네발 slam 17, 게 20, 젤리 cast 22, 버섯 25)만 고치면 새 클립 없이 맞출 수 있다. |
| 생물 파티클 (D) | 용 · 불새 · 호랑이 · 거북 · 궁기 · 도철 · 바다뱀을 파티클 점으로 그린다. 모양은 잘 나온다(그림 `docs/img/arcania_creatures.png`). 청룡 ④ 천룡추 한 번에 동시 입자 약 8.3만 개이고, 사신수 무기 4종은 파티클 예산을 거치지 않는다. 그림 텍스처 방식은 뿌린 점의 70~77%가 투명 칸에 떨어져 보이지 않는다. |

## 버그 · 누수 (분석 중 발견)

| 내용 | 근거 | 확인 |
|---|---|---|
| 직업 스킬 마나 · 재사용 대기가 두 번 곱해짐: 원본 표에 ×4를 걸고, 캐시 복사본에 다시 ×4 → 강베기 마나 4 → 64(의도 16) | `skills.js` `tuneJob`이 `J.JOB_SKILLS`와 `getSkill`(→ `jobs.js:168`의 복사본)에 각각 걸림 | 코드 확인 |
| `총칼SRCPP3`: 수명 1e11초 이미터 3종을 투사체가 지나는 매 틱 만들어, 1회에 보이지 않는 이미터가 약 62개 남음 | B §3 | 분석 |
| 원본 자동 감량 장치(`world_rules.js:164-170`)가 `mss` 이미터를 입자 1개로 셈 → 700입자짜리도 감량이 안 걸림 | B §0 | 분석 |
| 사신수 무기 파일과 spellbook이 파티클 예산을 건너뜀. 현무 방패를 들기만 해도 초당 약 5,200입자 | A §4 | 모의 |
| msdata에 없는 스펠 이름 3개 → 일부 콤보 마무리가 안 나감. `gear_*` 4개 · 활 3개 · 3D 무기 14개 클립이 사실상 재생 안 됨. `W3D_MAP` 두 벌 중 하나에 흑룡의 검이 빠짐 | A §4 | 분석 |
| 화살 판정을 대상 발밑으로 해서 수평 사격이 몸을 뚫고 지나감(관통 사격 · 후방 도약 사격 모의 적중 0) | A §4 | 모의 |
| 진짜 번개를 소환하는 스킬이 PvP · 파티 규칙을 무시함(청룡 강림 15발) | A §4 | 분석 |
| 공격하는 몹의 공격 클립이 판정 **뒤에** 시작됨(`mobs.js:143-147`). 걷기 속도 고정이라 발이 미끄러짐. 몹 리그에 피격 · 사망 클립 없음 | C §4 | 분석 |

## 이 저장소의 빌드와 다른 점 (각 보고서는 원본 파일 기준)

- "두 RP가 `minecraft:player`를 서로 덮어쓴다"(A §3, B §6): 원본끼리 그대로 넣으면 맞는 말이다. 하지만 v6.1부터 `tools/build_arcania.py`의 `merge_player`가 Bladework 플레이어 엔티티에 Arcania의 3D 무기 · 애니메이션을 합치고(Arcania의 `rpgw_*` 자세 컨트롤러는 뺌), Bladework RP의 `player.entity.json`은 묶지 않는다.
- "3D 무기 모델이 `rightArm`에 붙어 팔꿈치를 안 따라간다"(A §3): v6.1의 `patch_w3d`가 32개 모델을 `rightForearm`과 `bw_fp` 아래로 옮겼다.
- Arcania의 클릭 기반 자세 · 공격 컨트롤러와 `castKey` · 대시 · ③④ 입력은 v6.1 다리(`__bwBridge`)가 끈다. 그래도 두 팩이 `playAnimation`으로 서로의 클립을 끊는 문제는 스킬을 무기 기술로 옮길 때(1단계) 남는다.

## 다음에 할 일 (제안 순서)

1. **보스 `lead` 표** (엔진만 수정, 반나절): 판정과 몸 타격 어긋남 40건을 해소한다.
2. **파티클 감량** (빌드 패치):
   - `mss` max_particles 700→150, rate도 같은 비율로 줄임
   - msrun 이미터 예산 36→12
   - 1e11 이미터 수명 → 0.05
   - `cr_bighead` 3800→1200, `jj_bow` 1400→500, `hr_dome` 900→350
   - MAX_FX 100→60, 바닥 판 지름 상한 12블록
   - 플립북 128×1024로 축소
   - 감량 장치가 mss를 max_particles로 세도록 수정
3. **두 팩이 겹쳐 내는 타격 효과 정리**: 치명타 파티클이 두 팩에서 겹쳐 나오므로 정리한다. Bladework 휘두르기도 줄인다(반투명 스트로크 5→3장, `dustLane` 5→3개).
4. **직업 스킬 마나 이중 배율 수정** (스킬을 무기 기술로 옮기기 전까지 남는 경우).
5. **기술별 보스 클립**: 원본 파일을 건드리지 않는 방식(C §5)으로 진행한다.
   - 상태값은 `attack_state` 14개(+ `rpg:move`, `rpg:seq`, `rpg:phase` 0~2)로 늘린다.
   - 10종 기준 85~95시간 규모의 작업이다.

---

## A. 원본(Arcania / Line Age) 플레이어 스킬 · 능동기 전수 조사 — 동작과 연출

대상: `arc/bp/scripts`(Script API 1.19, 167개 파일), `arc/rp`. Bladework 쪽 비교 대상: `/home/user/Ya/bladework/RP`.
이 문서는 **원본이 실제로 하는 일**을 적는다. 변환 결정은 `bladework/docs/arcania_overhaul.md` 6장에 있고, 여기서는 그 결정에 필요한 사실만 정리한다.

### 0. 조사 방법과 숫자를 읽는 법

- 코드를 읽은 것에 더해, **136개 스킬을 모두 오프라인으로 실제 실행해서 측정**했다. 원본 스크립트를 복사본(`(임시 작업 폴더 — 보존 안 됨)/sim/scripts`)에 두고, `@minecraft/server`를 가짜 모듈로 바꿨다. 가짜 모듈은 틱 스케줄러, 플레이어 1명, 앞쪽 0.5~14블록에 놓은 더미 몹 6마리를 흉내 낸다. 하니스는 `(임시 작업 폴더 — 보존 안 됨)/tools/run_sim.mjs`, 원자료는 `(임시 작업 폴더 — 보존 안 됨)/sim/out.jsonl`이다.
- 측정값
  - **이미터**: `spawnParticle` 호출 수. 렉 지표로는 이것이 가장 믿을 만하다.
  - **n 합**: 각 호출에 넘긴 `variable.n`의 합. 원본 파티클 JSON은 `emitter_rate_instant.num_particles = variable.n`(예: `rp/particles/rpg_cr_line.json`)이라, 이 값이 실제 입자 수에 가깝다. `mss_*`(MagicSpells 이식) 파티클은 n을 넘기지 않아 1로 셌으므로, 그 스킬들은 이 값이 과소 집계된다.
  - **초당 최대**: 20틱 구간 하나에서 나온 이미터 수의 최댓값.
  - **타/몹**: `applyDamage` 호출 수 / 맞은 서로 다른 몹 수. 더미 6마리 기준이다.
  - **KB / TP**: 플레이어 자신에게 건 `applyKnockback` / `teleport` 횟수.
- ① 콤보 스킬은 4번 눌러서(누름 간격은 몇 틱) 4번 누른 합계를 적었다. 나머지는 1번 시전한 값이다. 쿨다운·마나 검사는 건너뛰고 효과 함수만 직접 호출했다.
- 시뮬레이션의 한계
  - 플레이어가 넉백으로 실제로 움직이지 않는다. 그래서 돌진기의 "지나가며 베기" 타수는 0이나 적게 나온다(`jw_warrior_2`, `j_crusader_2` 등).
  - 위치 기록이나 표식이 필요한 스킬(`jh_chrono_3` 되감기, `w_qq_3` 표식 도약)은 시뮬에서 아무 일도 하지 않았다. 아래 표에는 코드를 읽고 보충했다.
  - 파티클 예산(`pbudget.js`)은 시뮬에서 항상 통과한다. 그래서 측정값은 예산이 잘라 내기 **전의 상한**이다.

---

### 1. 스킬 발동과 실행 경로

#### 1.1 입력 → 스킬 선택

| 입력 | 처리 위치 | 결과 |
|---|---|---|
| 아이템 사용(클릭, 모바일은 길게 누르기) | `skills.js:478-483` `itemUse` → `castKey(p, isSneaking ? 2 : 1)` | ①(클릭) / ②(쉬프트+클릭) |
| 쉬프트 중 점프를 새로 누름 | `skills.js:462-474` `skillJumpTick` (`main.js:239-245`가 매 틱, 플레이어마다 호출) | ③ |
| 16틱(0.8초) 안에 쉬프트 2번 | `skills.js:448-460` `doubleSneakTick` | ④ (무기 스킬, 3차 직업 궁극기) |
| 공중에서 점프 한 번 더 | `dash.js:17-56` | 공용 대시(스킬 아님). Lv10 이상, 재사용 80초, `applyKnockback(…,3.4,0.5)`, `anim "dash"`, `fx_ring` + `fx_puff` ×6 |
| 현무의 방패: 누름 / 뗌 | `hyeonmu.js:125-172` (`itemStartUse`/`itemStopUse`/`itemReleaseUse`) | 누른 순간 6틱 패링 창. 5틱 안에 떼면 ①/②. 누르고 있으면 막기 |
| 주작의 활 3단 조준 중 클릭 | `skills.js:481`, `jujak.js releaseAim` | 쿨·마나 없이 발사 |

- 무엇이 나갈지는 **손에 든 아이템**이 정한다.
  - `WEAPON_SKILLS[typeId]`가 있으면 무기 스킬이다(`skills.js:424-428`).
  - 아니면 `rpg:jt_<path>` 직업 도구의 그 키 스킬이다(`skills.js:429-441`, `jobs.js:175-184`). 직업 스킬은 그 단계 전용 도구를 들어야만 나간다(`weaponOk`, `skills.js:231`).
- 스킬 잠금: `skill_lock.js`. 주작 3단 조준처럼 몸이 다른 곳에 있는 동안에는 모든 스킬과 대시를 막는다(`skills.js:423`, `dash.js:19`).

#### 1.2 비용과 재사용 대기

- **직업 스킬** `castWeaponSkill`(`skills.js:235-288`)
  - 순서: 직업 체인 확인 → 레벨 확인 → 도구 확인 → 연계 확인 → 쿨다운 → 마나 → `runEffect`.
  - 마나 = `mpCost = base × mpMul(전투Lv)`. 직업 스킬 배율은 0.55~1.3이다(`skills.js:58-60`).
  - 쿨다운 = `s.cd × (1 − 지능 cdr%)`(`skills.js:283-284`). 위력은 `power()`(`skills.js:213-228`, `JOB_K` 보정 `skills.js:363-383`)로 계산한다.
- **무기 스킬** `castWeaponSpecial`(`skills.js:385-417`)
  - `s.pre(p)`가 있으면 먼저 실행한다(재입력·모드 중 입력, 쿨·마나 없음).
  - 쿨·마나 값은 `WEAPON_TUNE`(`skills.js:36-47`, 사신수·사흉·흑룡)이 덮어쓴다. 렉스 무기는 정의값을 그대로 쓴다(`rex_skills.js:582-611`).
  - 위력 = `weaponDmg × SKILL_K`(`skills.js:346-361`). `SKILL_K`는 "가짜 표적 1마리 시뮬레이션"으로 맞춘 계수다.
  - 청룡 ③ 강림 중(170틱)에는 청룡 ③·④를 막는다(`skills.js:391-392`).
- **콤보 대기**: ① 콤보(2~4타)는 마지막 타에서 `ctx.setCd(8)`로 8초 대기를 건다(`warrior.js` `step()` 85-90, gap 26틱).
- **MagicSpells 연계**: 원본 yml의 `buffactive X castinstead Y` 모디파이어로 다음 단계를 연다(`msrun.js:119-147`). 다음 단계가 열려 있으면 쿨·마나 없이 이어진다(`skills.js:260-270`).

> **확인 필요한 버그 — 직업 스킬 비용이 두 번 조정된다.**
> - `skills.js:53`이 모듈을 읽을 때 `JOB_SKILLS`의 mp를 ×4, cd를 ×(1 / 1.25 / 1.3 / 1.4)로 바꾼다.
> - `getSkill`(`skills.js:76`)은 `allJobSkills()`(`jobs.js:165-171`)의 캐시 복사본에 `tuneJob`을 한 번 더 건다. 복사본은 새 객체라 WeakSet 검사를 통과한다.
> - 결과: **실제 시전 비용은 설계값의 mp ×4, cd ×(키 배수) 한 번 더**다. 예: 강베기 설계 16MP → 실효 64MP, 돌진 베기 설계 10초 → 실효 12.5초.
> - 메뉴(`skillsOfPath`)는 그 스킬을 한 번 시전하기 전까지 설계값을 보여 준다. 시뮬에서 같은 경로로 재현됐다. 아래 표에는 "실효 (설계)"로 둘 다 적었다. 개편에서 마나·쿨을 없애므로 영향은 없지만, 밸런스 비교 자료로 쓸 때 주의해야 한다.

#### 1.3 효과 엔진 4갈래

| 엔진 | 파일 | 쓰는 스킬 | 판정 | 파티클 |
|---|---|---|---|---|
| **wr형 손코딩**(전사·마법사·히든 직업) | `warrior.js`, `mage.js`, `reaper.js`, `hidden_jobs.js`. `runEffect`가 `RUN[s.wr]`를 부른다(`skills.js:293-296`) | 직업 50개 | 파일마다 같은 `hitter()`(예: `warrior.js:59-72`, 몹당 4틱 재타격 제한), `cone()`·`foes()` 부채꼴/원 판정 | 파일마다 복사된 `pt()`(`warrior.js:36-45`). 예산 `pbudget.spend` 거침 |
| **MagicSpells 인터프리터** | `msrun.js` + `msdata.js`(1.3MB, 자바 yml 자동 변환) | 설원 궁수·매의 눈·사냥꾼·야수왕·무녀·수호기사 18개 | `AreaEffect`·`Pain`·`Drainlife`·투사체(`msrun.js:149-360`) | `rpg:mss_<해시>` 610개(파티클 파일 830개 중 610개). 플레이어당 **틱당 이미터 36개** 상한(`msrun.js:26-33`) |
| **spellbook / elements** | `spellbook.js:732` `cast`, `elements.js:70` `ELEMENTS` | 궁수·성직자·대주교·성전사 12개 | `M.area`·`M.proj`(`ms.js:234, 318`) | `ms_curve/ms_ball/ms_helix/ms_star`(`ms.js` `eq`·`ball`·`helix`·`star`), `vfx_*`. **예산 없음** |
| **무기 손코딩** | `cheongryong.js`, `baekho.js`, `jujak.js`, `hyeonmu.js`, `fiends.js`, `heukryong.js`, `rex_skills.js` | 무기 56개 | 파일마다 `hitter` | 파일마다 `pt()`/`fx()`. `heukryong`·`fiends`·`rex_skills`만 `spend` 사용. **사신수 4파일(`cheongryong.js:24`, `baekho.js:33`, `jujak.js:36`, `hyeonmu.js:48`)은 예산 없음** |

#### 1.4 공용 실행 부품

- **모션** `M.anim(p, name)`(`ms.js:187-193`)과 `skills.anim`(`skills.js:201-208`)은 같은 코드의 복사본이다.
  - `p.playAnimation("animation.rpg.<name>", {blendOutTime: 0.15})`를 부르고, 실패하면 `/playanimation` 명령으로 다시 시도한다.
  - 3D 무기를 들고 있으면 `W3D_MAP`이 이름을 바꾼다. 활 계열은 `shoot→w3d_bow_shot` 등, 근접 계열은 `shoot/cast→w3d_m_thrust`, `shoot_up→w3d_m_upslash`, `raise→w3d_m_raise`다(`ms.js:177-186`, `skills.js:191-200`).
  - **두 복사본의 목록이 다르다.** `ms.js`의 `W3D_MELEE`에는 `rpg:heukryong_sword`가 없다. 대부분의 스킬이 `M.anim`을 쓰므로, 흑룡의 검은 일반 클립으로 나간다.
- **시간 진행**
  - `later(t, fn)` = `system.runTimeout`(`ms.js:202`, 각 파일에 복사본 있음).
  - 투사체와 생물 연출은 스킬마다 `system.runInterval(…,1)`을 하나씩 연다(`ms.js:318-376`, `msrun.js:325`, `rex_skills.js:144-170 creature()`).
  - 중앙 스케줄러는 없다. 시전 1번이 수십~수백 개의 타임아웃 클로저를 만든다.
- **MagicSpells 원형**(`ms.js:1-30` 표): `multi`/`multiOn`(DELAY 시퀀스), `leap`(넉백식 도약), `shadowstep`(대상 등 뒤 1.3~1.4블록으로 텔레포트), `toss`, `stun`(구속 11 + 나약함 4), `dot`, `proj`(틱마다 위치를 옮기며 `getEntities` 검사).
- **판정 대상** `M.around`(`ms.js:227-232`)는 `getEntities` 반경 검색이다. PvP가 켜져 있으면 다른 플레이어도 대상에 넣는다(`world_rules.js`).
- **카메라**
  - `camerashake add @s <세기> <초> positional`: 53개 스킬이 쓴다.
  - `p.camera.setCamera("minecraft:free", …)`·`fade`·`fov_set`: 13개 스킬이 쓴다(`cheongryong.js:700`, `baekho.js:357`, `jujak.js:54` 등).
- **엔티티 소환**: 플레이어 스킬은 `minecraft:lightning_bolt`(청룡 ①·③, 폭풍의 군주 ④)와 `rpg:jj_decoy`(주작 ① 3단 조준 때 남는 몸)만 소환한다. `rpg:fx` 엔티티는 보스 전용이다(`bosses.js:133`).
- **파티클 예산** `pbudget.js`
  - "지금 살아 있는 입자 수"를 추정한다.
  - prio 0은 15만까지, prio 1(장식)은 4.5만, prio 2(큰 장식)는 2.8만에서 생략한다(`pbudget.js:6-7`).
  - 서버 전체 공용 추정치이고, 클라이언트(iPad) 부하를 직접 재지는 않는다.

---
### 2. 스킬 전수 표 (136개 = 직업 80 + 무기 56)

열 설명
- **키**: ① 클릭, ② 쉬프트+클릭, ③ 쉬프트+점프, ④ 쉬프트 2번.
- **CD/MP**: 직업 스킬은 "실효 (설계)" 값이다(1.2의 두 번 조정 버그). 무기 스킬은 `WEAPON_TUNE` 값이다. 실제 마나는 여기에 레벨 배율 0.45~1.3이 곱해진다.
- **구현**: 효과 함수의 `파일:줄`. `msdata`는 MagicSpells 루트 스펠 이름이다.
- **타/몹**: 더미 6마리 기준이다(0장 참고).
- **모션**: `클립@틱`. 접두사 `animation.rpg.`는 생략했다. `w3d_*`는 3D 무기를 들었을 때 바뀐 이름이다.
- **몸**: `KB×n(돌진 h=수평 세기, 도약 v=위, 낙하 v=아래)`, `TP×n` = 텔레포트 횟수, `+효과` = 자신에게 거는 효과.
- **VFX**: `이미터 총수 / 초당 최대 · 상위 파티클 id×횟수`(`rpg:` 생략).
- **틱**: 마지막 효과(파티클·판정·이동)가 나온 시전 후 틱이다.

| # | 직업/무기 | 스킬 | id | 키 | CD/MP | 구현 | 하는 일(원본 설명 요약) | 타/몹 | 모션 | 몸 | VFX | 소리 · 카메라 | 틱 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 전사 | 강베기 | `jw_warrior_1` | ① | 0.5s/64 (설계 0.5/16) | warrior:120 `w_bash` | 2타 콤보: 가로 베기 → 대각 베기. 강철 호와 쇳불똥. | 4/1 | slash@0 | 제자리 | 16 / 16 · wr_arc×8, wr_spark×8 | random.anvil_land, game.player.attack.sweep | 8 |
| 2 | 전사 | 돌진 베기 | `jw_warrior_2` | ② | 12.5s/192 (설계 10/48) | warrior:134 `w_dash` | 앞으로 6칸 돌진하며 지나간 적을 베고 끝에서 한 번 더 벤다. | 0/0 | dash@0 | KB×1(돌진 h2.4) | 7 / 7 · wr_dust×6, wr_arc×1 | mob.phantom.swoop, game.player.attack.sweep | 7 |
| 3 | 전사 | 대지 강타 | `jw_warrior_3` | ③ | 22s/256 (설계 16.9/64) | warrior:149 `w_slam` | 살짝 뛰어 내려찍어 땅 고리와 흙먼지, 주변 적을 살짝 띄운다. | 3/3 | w3d_m_raise@0 smash@7 | KB×2(도약 v0.55,낙하 v-1.2) | 3 / 3 · wr_ring×1, wr_dust×1, wr_spark×1 | random.explode, random.anvil_land 흔들림 | 10 |
| 4 | 기사 | 월광 연참 | `jw_swordmaster_1` | ① | 0.5s/96 (설계 0.5/24) | warrior:197 `sm_combo` | 3타 콤보: 달빛 호마다 잔상이 따라오고, 3타에 초승달 검기가 9칸 날아간다. | 9/4 | slash@0 slash_down@8 slash@19 | 제자리 | 39 / 34 · mn_star×17, mn_arc×16, mn_glyph×4 | random.orb, game.player.attack.sweep | 23 |
| 5 | 기사 | 섬월 | `jw_swordmaster_2` | ② | 15.6s/320 (설계 12.5/80) | warrior:225 `sm_flash` | 10칸을 꿰뚫고 지나가며 최대 3명을 베고, 0.5초 뒤 X자 베기 자국이 터진다. | 6/3 | dash@0 | KB×1(돌진 h2.8) +resistance | 18 / 18 · mn_arc×6, mn_star×5, mn_glyph×4 | random.orb, mob.phantom.swoop | 10 |
| 6 | 기사 | 만월 회전 | `jw_swordmaster_3` | ③ | 23.7s/352 (설계 18.2/88) | warrior:268 `sm_spin` | 회전 베기로 달빛 고리를 그리고 바닥에 달 문양을 남긴다. 적을 살짝 끌어당긴다. | 3/3 | spin@0 | 제자리 | 11 / 11 · mn_star×6, mn_arc×3, mn_glyph×2 | random.orb, game.player.attack.sweep | 16 |
| 7 | 검황 | 만월 연참 | `jw_sword_emperor_1` | ① | 0.5s/112 (설계 0.5/28) | warrior:197 `sm_combo(emp)` | 4타 콤보: 호마다 별가루 잔상, 4타에 보름달처럼 둥근 검기가 13칸 날아간다. | 10/5 | slash@0 slash_down@12 | 제자리 | 49 / 39 · mn_star×24, mn_arc×16, mn_glyph×6 | random.orb, game.player.attack.sweep | 32 |
| 8 | 검황 | 월영 섬 | `jw_sword_emperor_2` | ② | 15.6s/384 (설계 12.5/96) | warrior:225 `sm_flash(emp)` | 12칸을 꿰뚫고 최대 5명을 베고, X자 자국이 터진 뒤 남은 달그림자 분신이 한 번 더 벤다… | 9/3 | dash@0 | KB×1(돌진 h3.2) +resistance | 43 / 34 · mn_arc×18, mn_star×11, mn_line×10 | random.orb, game.player.attack.sweep | 22 |
| 9 | 검황 | 월식 회전 | `jw_sword_emperor_3` | ③ | 23.7s/416 (설계 18.2/104) | warrior:268 `sm_spin(emp)` | 두 번 회전하며 바닥에 검게 가려진 월식 문양을 남기고, 붉은 테 고리가 터진다. | 10/4 | spin@0 | 제자리 | 20 / 20 · mn_star×10, mn_arc×8, mn_glyph×2 | random.orb, game.player.attack.sweep 흔들림 | 16 |
| 10 | 검황 | 월하 일섬 | `jw_sword_emperor_4` | ④ | 88.2s/880 (설계 63/220) | warrior:295 `se_ult` | 하늘이 어두워지고 거대한 달이 뜬다. 발도 일섬이 앞쪽 전체를 가르고 달이 갈라지며 늦게 베임… | 11/6 | iai_ready@0 iai_dash@14 | KB×1(돌진 h2.2) +resistance | 61 / 36 · mn_arc×23, mn_glyph×18, mn_star×12 | ambient.weather.thunder, beacon.power_select 카메라 흔들림 | 30 |
| 11 | 광전사 | 혈참 회전 | `jw_berserker_1` | ① | 0.6s/96 (설계 0.6/24) | warrior:348 `bk_spin` | 2타 회전 베기, 준 피해의 5% 흡혈. 격노면 범위·피해 증가. | 10/3 | spin@0 | 제자리 | 18 / 18 · bl_drop×10, bl_arc×8 | game.player.attack.sweep | 12 |
| 12 | 광전사 | 분노 폭주 | `jw_berserker_2` | ② | 39.1s/400 (설계 31.3/100) | warrior:366 `bk_rage` | 6초 동안 힘·속도 증가, 분노 +25. 격노면 10초 · 힘 2단계. | 0/0 | w3d_m_raise@0 | +strength/speed | 14 / 3 · bl_mist×13, bl_drop×1 | mob.ravager.roar | 120 |
| 13 | 광전사 | 혈열 강타 | `jw_berserker_3` | ③ | 22s/320 (설계 16.9/80) | warrior:399 `bk_slam` | 뛰어 내려찍어 피 균열이 세 방향으로 뻗는다. 격노면 다섯 방향 · 더 길게. | 1/1 | w3d_m_raise@0 smash@7 | KB×2(도약 v0.6,낙하 v-2) | 5 / 5 · bl_crack×3, bl_drop×1, bl_mist×1 | random.explode, mob.ravager.bite 흔들림 | 10 |
| 14 | 파괴자 | 대지 가르기 | `jw_destroyer_1` | ① | 0.6s/112 (설계 0.6/28) | warrior:436 `ds_combo` | 3타 콤보: 불씨 호 두 번 → 내려찍어 앞으로 10칸 용암 균열과 바위판. 격노면 14칸. | 9/4 | slash@0 slash_down@4 slash@12 | 제자리 | 16 / 16 · dr_rock×5, dr_arc×4, dr_ember×3 | game.player.attack.sweep, fire.ignite 흔들림 | 14 |
| 15 | 파괴자 | 용린 폭주 | `jw_destroyer_2` | ② | 39.1s/480 (설계 31.3/120) | warrior:366 `bk_rage(dr)` | 8초 동안 힘 2·속도·저항, 근접으로 때릴 때마다 작은 불꽃 충격파. 격노면 12초. | 0/0 | w3d_m_raise@0 | +strength/speed/resistance | 18 / 3 · dr_ember×17, dr_burst×1 | mob.ravager.roar | 160 |
| 16 | 파괴자 | 낙룡 강하 | `jw_destroyer_3` | ③ | 27s/480 (설계 20.8/120) | warrior:399 `bk_slam(dr)` | 높이 뛰어 잠깐 머물렀다 내리꽂아 불꽃 분출 · 바위 · 사방 용암 균열. | 4/4 | w3d_m_raise@0 smash@14 | KB×2(도약 v1.35,낙하 v-2) +slow_falling | 10 / 10 · dr_crack×6, dr_ember×2, dr_burst×1 | mob.enderdragon.flap, random.explode 흔들림 | 17 |
| 17 | 파괴자 | 용멸 | `jw_destroyer_4` | ④ | 88.2s/880 (설계 63/220) | warrior:465 `ds_ult` | 도끼를 치켜들어 불씨를 모은 뒤 내려찍으면 세 갈래 균열이 16칸 갈라지며 불기둥이 솟고, 끝… | 7/6 | w3d_m_raise@0 smash@12 | +resistance | 77 / 43 · dr_burst×40, dr_rock×25, dr_ember×5 | random.explode, mob.enderdragon.growl 흔들림 | 31 |
| 18 | 설원 궁수 | 혹한의 연격 | `j_sniper_1` | ① | 8s/240 (설계 8/60) | msdata `네일링RCmulti` | 뒤로 뛰며 얼음 칼날 탄을 흩뿌린다. | 12/3 | w3d_bow_shot@0 | KB×8(돌진 h2,도약 v0.6) | 24 / 8 · mss_4643f32fbc×8, mss_341c2a5531×8, mss_aa6ed9f06b×4 | random.bow, mob.creeper.death | 52 |
| 19 | 설원 궁수 | 혹한의 폭풍 | `j_sniper_2` | ② | 62.5s/720 (설계 50/180) | msdata `네일링SRCmulti` | 그림자 이동 후 얼음 폭풍이 주변을 갈아 낸다. | 55/5 | w3d_bow_up@0 | KB×1(돌진 h1,도약 v1) TP×1 | 35 / 35 · mss_b9298da19d×7, mss_52518897ed×5, mss_d7163e39c8×5 | mob.creeper.death, mob.creeper.say | 119 |
| 20 | 설원 궁수 | 빙결 질주 | `j_sniper_3` | ③ | 42.3s/480 (설계 32.5/120) | msdata `네일링SLCmulti2` | 6번 돌진하며 얼음 타원을 남긴다. | 36/4 | dash@0 | KB×6(돌진 h1.5) | 70 / 40 · mss_59c2a478e0×7, mss_7a5f8d7a1f×7, mss_1eba10c593×7 | mob.creeper.death, mob.creeper.say | 95 |
| 21 | 매의 눈 | 그림자 다섯 갈래 | `j_hawkeye_1` | ① | 8s/320 (설계 8/80) | msdata `쉐도어RCmultiM` | 다섯 갈래 그림자 탄, 맞은 곳에 보랏빛 소용돌이. | 4/1 | w3d_bow_shot@0 | 제자리 | 236 / 118 · mss_86148bc85d×56, mss_14c487720d×56, mss_d49fd7f3ce×56 | - | 38 |
| 22 | 매의 눈 | 암흑 강림 | `j_hawkeye_2` | ② | 93.8s/960 (설계 75/240) | msdata `쉐도어SRCmulti` | 암흑 구체가 주변을 끌어당기며 흡혈, 마지막에 대폭발. | 96/6 | w3d_bow_up@0 | 제자리 | 58 / 24 · mss_7c3d046cd1×12, mss_a01602a4f9×12, mss_f8f753a3f2×12 | - | 170 |
| 23 | 매의 눈 | 그림자 나선 | `j_hawkeye_3` | ③ | 50.7s/560 (설계 39/140) | msdata `쉐도어SLCmulti` | 사방으로 나선을 퍼뜨려 적을 침묵시킨다. | 4/4 | w3d_bow_up@0 | 제자리 | 15 / 15 · mss_3648d0df66×5, mss_b2edcef323×5, mss_166c24751a×5 | - | 5 |
| 24 | 현상금 사냥꾼 | 영혼 수확 돌격 | `j_hunter_1` | ① | 8s/240 (설계 8/60) | msdata `바이던트RCMulti1` | 두 번 돌진하며 4겹 타원으로 생명력을 수확한다. | 18/3 | thrust@0 | KB×8(돌진 h1.5) | 96 / 48 · mss_f2022556ac×16, mss_00c133f426×8, mss_1d1e2a9e6d×8 | mob.blaze.hit, mob.wither.shoot | 56 |
| 25 | 현상금 사냥꾼 | 영혼 낙인 | `j_hunter_2` | ② | 39.1s/480 (설계 31.3/120) | msdata `바이던트SRCPP1` | 앞의 적을 띄우고 20번 연속으로 영혼을 찢는다. | 3/1 | thrust@0 | 제자리 | 29 / 25 · mss_fa1fafab6f×4, mss_5ad7edfab5×4, mss_2edb0523aa×4 | mob.wither.shoot, mob.wither.death | 24 |
| 26 | 현상금 사냥꾼 | 영혼의 소용돌이 | `j_hunter_3` | ③ | 42.3s/480 (설계 32.5/120) | msdata `바이던트SLCmulti1` | 거대한 영혼 나선이 몇 번이고 주변을 휩쓴다. | 20/5 | w3d_bow_up@0 | +speed | 88 / 14 · mss_f5aadf63f6×16, mss_dde3018a13×16, mss_634b45543c×16 | mob.wither.shoot, mob.wither.death | 150 |
| 27 | 야수왕 | 도살 | `j_beastlord_1` | ① | 10s/320 (설계 10/80) | msdata `도살자RCaera1` | 도살자의 원형 베기. | 3/3 | spin@0 | 제자리 | 40 / 40 · mss_0fe25ea525×4, mss_f9846f3e8f×4, mss_373b2f1a1d×4 | mob.wither.shoot | 3 |
| 28 | 야수왕 | 살점 폭발 | `j_beastlord_2` | ② | 46.9s/720 (설계 37.5/180) | msdata `도살자SRCaera1` | 3색 구가 퍼지며 주변을 약화·침묵시킨다. | 4/4 | smash@0 | 제자리 | 9 / 9 · mss_d2cc6a78fa×3, mss_056490f5ea×1, mss_899d7f7f81×1 | mob.irongolem.throw, mob.husk.hurt | 0 |
| 29 | 야수왕 | 학살 | `j_beastlord_3` | ③ | 67.6s/800 (설계 52/200) | msdata `도살자SLCMultiM` | 붙잡은 적을 수십 번 베고 큰 피의 회오리로 끝낸다. | 21/5 | slash@0 | 제자리 | 208 / 85 · mss_4298dff274×11, mss_56bd9ae9b7×11, mss_ea33ddc8fb×11 | mob.wither.shoot, random.explode | 65 |
| 30 | 영혼 수확자 | 사신의 낫질 | `jr_soul_reaper_1` | ① | 0.5s/112 (설계 0.5/28) | reaper:130 `rp_combo` | 3타: 낫을 크게 휘두름 → 반대로 → 한 바퀴 돌며 주변 적을 끌어당겨 거둠(영혼 조각). … | 9/3 | slash@0 spin@4 slash@8 | 제자리 | 21 / 21 · sr_slash×8, sr_burst×6, sr_mist×4 | game.player.attack.sweep, mob.phantom.swoop | 10 |
| 31 | 영혼 수확자 | 영혼 사슬 | `jr_soul_reaper_2` | ② | 18.8s/384 (설계 15/96) | reaper:162 `rp_chain` | 앞 14칸 최대 네 명에게 영혼 사슬을 던져 2초 묶고 끌어당긴다. 사슬에 묶인 적에게 낙인(… | 8/4 | w3d_m_thrust@0 | 제자리 | 68 / 36 · sr_chain×56, mc_ring×4, mc_poly×4 | random.chestopen, mob.phantom.swoop | 40 |
| 32 | 영혼 수확자 | 망령 행진 | `jr_soul_reaper_3` | ③ | 25.4s/448 (설계 19.5/112) | reaper:189 `rp_wraith` | 망령이 되어 주변 적 사이를 세 번 꿰뚫고 지나가며 벤다. 영혼 3개마다 한 번 더 (최대 6… | 3/3 | 없음 | TP×3 +invisibility/resistance | 11 / 10 · sr_mist×4, sr_wisp×3, sr_slash×3 | mob.phantom.swoop, mob.wither.ambient | 25 |
| 33 | 영혼 수확자 | 영혼 수확 | `jr_soul_reaper_4` | ④ | 88.2s/960 (설계 63/240) | reaper:214 `rp_ult` | 발밑에 죽음의 진, 등 뒤에 거대한 낫. 주변 적의 영혼을 뽑아 낫에 모은 뒤 크게 한 바퀴 … | 5/5 | w3d_m_raise@0 spin@32 | +resistance | 57 / 38 · sr_burst×18, mc_ring×13, sr_wisp×12 | mob.vex.charge, mob.wither.spawn 카메라 흔들림 | 36 |
| 34 | 시간술사 | 초침 베기 | `jh_chrono_1` | ① | 0.5s/96 (설계 0.5/24) | hidden_jobs:129 `tm_combo` | 3타: 시곗바늘 칼날이 몸 앞을 휙 돌며 벰 → 반대로 → 발밑 시계판이 돌다 터짐. 맞힐 때… | 9/3 | slash@0 spin@4 slash@12 | 제자리 | 22 / 22 · tm_hand×8, tm_burst×7, mc_ring×3 | random.click, game.player.attack.sweep 흔들림 | 14 |
| 35 | 시간술사 | 정지 구슬 | `jh_chrono_2` | ② | 18.8s/384 (설계 15/96) | hidden_jobs:171 `tm_freeze` | 날아간 구슬이 터지면 시계판과 톱니가 펼쳐져 주변 적을 2초 멈춤. 풀릴 때 멈춘 동안 받은 … | 6/3 | cast@0 | 제자리 | 13 / 10 · mc_ring×3, tm_burst×3, mc_spoke×2 | random.click, block.bell.hit | 43 |
| 36 | 시간술사 | 되감기 | `jh_chrono_3` | ③ | 16.9s/320 (설계 13/80) | hidden_jobs:194 `tm_rewind` | 2초 전 자리로 되돌아가고, 지나온 길의 잔상들이 한꺼번에 벤다. 시간 조각 3개가 있으면 써… | (시뮬 불가) 지나온 자리 수만큼 | spin@0 (코드 hidden_jobs:198) | TP×1(2초 전 위치) | tm_sand 1 + 지나온 위치마다 tm_hand(n40) 1개 | (코드) | ≈ 2+기록 수 |
| 37 | 시간술사 | 시간 붕괴 | `jh_chrono_4` | ④ | 88.2s/960 (설계 63/240) | hidden_jobs:212 `tm_ult` | 바닥에 거대한 시계판(바늘이 거꾸로 돎)과 톱니 넷, 모래가 쏟아짐. 안의 적은 느려지다 멈추… | 11/5 | raise@0 | 제자리 | 34 / 14 · tm_burst×13, tm_sand×9, tm_gear×4 | block.bell.hit, block.bell.resonate 흔들림 | 82 |
| 38 | 심연의 기사 | 심연 베기 | `jh_abyss_1` | ① | 0.5s/96 (설계 0.5/24) | hidden_jobs:261 `ab_combo` | 3타: 검은 호와 칼을 따라 뻗는 촉수 → 반대로 → 앞 바닥에서 촉수 다섯이 솟아 띄움. 마… | 9/3 | slash@0 slash_down@4 slash@8 | 제자리 | 12 / 12 · ab_tendril×8, ab_arc×3, ab_mist×1 | game.player.attack.sweep, mob.warden.attack_impact 흔들림 | 10 |
| 39 | 심연의 기사 | 끌어당기는 손 | `jh_abyss_2` | ② | 17.3s/352 (설계 13.8/88) | hidden_jobs:277 `ab_grasp` | 앞쪽 바닥에서 검은 촉수 여섯이 차례로 솟아 적을 붙잡고 내 쪽으로 끌어온다. | 3/3 | w3d_m_thrust@0 | 제자리 | 9 / 9 · ab_tendril×9 | mob.warden.dig, mob.warden.attack_impact | 16 |
| 40 | 심연의 기사 | 공허 돌진 | `jh_abyss_3` | ③ | 15.2s/352 (설계 11.7/88) | hidden_jobs:289 `ab_void` | 검은 구멍으로 들어가 앞 12칸 안 적의 뒤 구멍에서 튀어나와 벤다. | 2/2 | 없음 | TP×1 | 4 / 4 · ab_void×2, ab_arc×1, ab_burst×1 | mob.endermen.portal, game.player.attack.sweep | 3 |
| 41 | 심연의 기사 | 심연화 | `jh_abyss_4` | ④ | 88.2s/800 (설계 63/200) | hidden_jobs:304 `ab_ult` | 7초(침식 100이면 12초) 동안 등에 촉수 날개가 돋고 힘·속도·저항 · 근접 흡혈 · 스… | 4/4 | w3d_m_raise@0 | +strength/speed/resistance | 123 / 25 · ab_tendril×120, ab_mist×1, ab_void×1 | mob.warden.roar, mob.warden.heartbeat 흔들림 | 172 |
| 42 | 혼령 인도자 | 혼령 지휘 | `jh_spirit_1` | ① | 0.5s/96 (설계 0.5/24) | hidden_jobs:362 `sp_command` | 3타: 혼령 늑대가 조준한 적에게 달려가 문다 → 한 번 더 → 혼령 곰이 달려가 들이받아 띄… | 5/2 | cast@0 | 제자리 | 12 / 12 · sp_beast×4, sp_wisp×4, sp_burst×4 | mob.wolf.growl, mob.wolf.bark | 16 |
| 43 | 혼령 인도자 | 까마귀 떼 | `jh_spirit_2` | ② | 17.3s/352 (설계 13.8/88) | hidden_jobs:377 `sp_crows` | 혼령 까마귀 열둘이 부채꼴로 14칸 날아가며 쪼고, 쪼인 적은 2초 실명. | 2/2 | shoot_up@0 | 제자리 | 12 / 12 · sp_beast×12 | mob.parrot.fly | 18 |
| 44 | 혼령 인도자 | 수호 사슴 | `jh_spirit_3` | ③ | 27s/416 (설계 20.8/104) | hidden_jobs:387 `sp_deer` | 혼령 사슴이 나타나 주변 아군을 치유(15% + 재생)하고, 뿔 돌진으로 앞 9칸 적을 밀어낸… | 1/1 | raise@0 | 제자리 | 4 / 4 · sp_beast×2, sp_heal×2 | block.amethyst_block.chime, mob.horse.gallop | 19 |
| 45 | 혼령 인도자 | 백귀 행렬 | `jh_spirit_4` | ④ | 88.2s/960 (설계 63/240) | hidden_jobs:400 `sp_ult` | 뒤에서 늑대 · 사슴 · 곰 · 까마귀 혼령 스물넷이 여섯 줄로 앞 24칸을 휩쓸고 지나간다.… | 6/6 | raise@0 | 제자리 | 29 / 20 · sp_beast×24, mc_ring×2, mc_rune×1 | mob.horse.gallop, mob.wolf.howl | 40 |
| 46 | 마법사 | 마력탄 | `jm_mage_1` | ① | 0.5s/64 (설계 0.5/16) | mage:109 `mg_bolt` | 3연: 손끝 작은 마법진에서 조준한 곳으로 마력탄. 3번째는 큰 마력탄(주변 폭발). 마지막 … | 4/1 | w3d_m_thrust@0 | 제자리 | 28 / 28 · mc_ring×8, mc_rune×4, mc_poly×4 | mob.evocation_illager.cast_spell | 7 |
| 47 | 마법사 | 비전 폭발 | `jm_mage_2` | ② | 15.6s/256 (설계 12.5/64) | mage:120 `mg_burst` | 발밑에 마법진을 그리고 0.6초 뒤 비전 폭발, 주변 적을 밀어낸다. | 3/3 | w3d_m_raise@0 | 제자리 | 7 / 7 · mc_ring×3, mc_rune×1, mc_poly×1 | beacon.power_select, random.explode 흔들림 | 12 |
| 48 | 마법사 | 순간이동 | `jm_mage_3` | ③ | 11.8s/192 (설계 9.1/48) | mage:134 `mg_blink` | 출발 자리와 도착 자리에 마법진을 남기며 바라보는 쪽으로 8칸 순간이동. | 0/0 | 없음 | TP×1 | 8 / 8 · mc_ring×2, mc_rune×2, mc_poly×2 | mob.endermen.portal | 1 |
| 49 | 화염 수도사 | 원소 연탄 | `jm_elementalist_1` | ① | 0.5s/96 (설계 0.5/24) | mage:154 `el_combo` | 3타: 화염탄(불붙음) → 얼음탄(느려짐) → 불·얼음 삼각 봉인 두 개에서 큰 원소탄 두 발… | 6/3 | w3d_m_thrust@0 | 제자리 | 54 / 54 · mc_ring×24, mc_poly×16, mc_rune×5 | mob.blaze.shoot, random.glass | 7 |
| 50 | 화염 수도사 | 원소 폭발진 | `jm_elementalist_2` | ② | 18.8s/384 (설계 15/96) | mage:173 `el_erupt` | 바라본 곳 바닥에 붉은 마법진과 푸른 육망성 → 불기둥과 얼음 가시가 고리 모양으로 솟는다. | 3/3 | w3d_m_raise@0 | 제자리 | 28 / 28 · mc_ring×7, el_flame×7, el_spike×6 | mob.evocation_illager.prepare_attack, random.explode 흔들림 | 14 |
| 51 | 화염 수도사 | 화염 운석 | `jm_elementalist_3` | ③ | 27s/448 (설계 20.8/112) | mage:193 `el_meteor` | 목표 위 하늘에 봉인 마법진을 그리고 거대한 화염 운석을 떨어뜨린다. | 3/3 | w3d_m_raise@0 | 제자리 | 24 / 14 · mc_ring×8, el_flame×8, mc_poly×3 | mob.blaze.breathe, mob.ghast.fireball 흔들림 | 28 |
| 52 | 대마법사 | 성좌 탄막 | `jm_archmage_1` | ① | 0.5s/112 (설계 0.5/28) | mage:214 `am_combo` | 4타: 등 뒤 세 자리에 작은 성좌 마법진이 떠 별탄을 쏜다. 4타는 셋이 함께. | 4/1 | cast@0 | 제자리 | 38 / 38 · mc_ring×12, mc_rune×6, mc_poly×6 | random.orb, mob.evocation_illager.cast_spell | 16 |
| 53 | 대마법사 | 삼위 마법진 | `jm_archmage_2` | ② | 21.9s/480 (설계 17.5/120) | mage:232 `am_trinity` | 목표 위 하늘에 세 원이 이어진 큰 마법진을 펼치고, 원마다 빛줄기가 차례로 내리꽂힌다. | 4/4 | raise@0 | 제자리 | 69 / 63 · mc_ring×38, mc_poly×7, mc_line×7 | random.explode, beacon.deactivate | 29 |
| 54 | 대마법사 | 시간 결계 | `jm_archmage_3` | ③ | 30.4s/512 (설계 23.4/128) | mage:252 `am_time` | 발밑에 성좌 마법진을 펼쳐 안의 적을 느리게 하다 멈춰 세우고, 시간이 다시 흐르며 터진다. | 8/4 | raise@0 | 제자리 | 60 / 50 · mc_ring×37, as_dust×10, mc_poly×6 | beacon.power_select, block.bell.hit 흔들림 | 72 |
| 55 | 대마법사 | 천체 붕괴 | `jm_archmage_4` | ④ | 88.2s/960 (설계 63/240) | mage:268 `am_ult` | 하늘에 거대한 성좌 마법진이 펼쳐져 별 운석 열네 개가 쏟아지고, 마지막에 거대한 빛기둥이 내… | 11/5 | raise@0 | +resistance | 79 / 54 · mc_ring×40, as_burst×11, as_proj×10 | random.explode, ambient.weather.thunder 카메라 흔들림 | 72 |
| 56 | 뇌전 마도사 | 뇌창 | `jm_stormcaller_1` | ① | 0.5s/96 (설계 0.5/24) | mage:302 `lt_combo` | 3연: 손끝 마법진에서 번개 창. 3번째는 끊어진 호 마법진에서 세 갈래 번개 창. | 4/1 | w3d_m_thrust@0 | 제자리 | 42 / 42 · mc_ring×12, lt_proj×6, lt_bolt×6 | ambient.weather.lightning.impact, ambient.weather.thunder | 5 |
| 57 | 뇌전 마도사 | 뇌전 결계 | `jm_stormcaller_2` | ② | 21.9s/416 (설계 17.5/104) | mage:319 `sc_field` | 바라본 곳 바닥에 봉인 마법진을 펼쳐 4초 동안 안의 적에게 낙뢰가 떨어진다. | 9/4 | w3d_m_raise@0 | 제자리 | 29 / 15 · lt_bolt×9, lt_burst×9, mc_ring×6 | ambient.weather.lightning.impact, beacon.power_select | 74 |
| 58 | 뇌전 마도사 | 연쇄 번개 | `jm_stormcaller_3` | ③ | 16.9s/352 (설계 13/88) | mage:334 `sc_chain` | 조준한 적에서 시작해 최대 여섯 명에게 번개가 튀고, 맞은 적마다 삼각 봉인이 새겨진다. | 4/4 | w3d_m_thrust@0 | 제자리 | 72 / 72 · mc_ring×38, mc_poly×21, mc_rune×5 | ambient.weather.lightning.impact | 6 |
| 59 | 폭풍의 군주 | 천뢰창 | `jm_stormlord_1` | ① | 0.5s/112 (설계 0.5/28) | mage:302 `lt_combo(4)` | 4연: 번개 창, 4번째는 큰 끊어진 호 마법진에서 다섯 갈래 번개 창. | 4/1 | cast@0 shoot@3 | 제자리 | 46 / 46 · mc_ring×12, lt_proj×8, lt_bolt×8 | ambient.weather.lightning.impact, ambient.weather.thunder | 4 |
| 60 | 폭풍의 군주 | 폭풍 영역 | `jm_stormlord_2` | ② | 25s/512 (설계 20/128) | mage:359 `sl_storm` | 다섯 개의 봉인 마법진이 흩어져 돌며 4초 동안 각자 낙뢰를 떨어뜨린다. | 6/2 | raise@0 | 제자리 | 80 / 64 · mc_ring×36, mc_poly×17, lt_bolt×9 | ambient.weather.lightning.impact, ambient.weather.thunder | 78 |
| 61 | 폭풍의 군주 | 뇌신포 | `jm_stormlord_3` | ③ | 27s/544 (설계 20.8/136) | mage:376 `sl_cannon` | 앞에 육망성 마법진을 세워 기를 모은 뒤 22칸 거대한 번개포를 쏜다. | 4/4 | shoot@0 | 제자리 | 42 / 42 · mc_ring×20, lt_burst×8, lt_spark×5 | beacon.power_select, ambient.weather.thunder 카메라 흔들림 | 14 |
| 62 | 폭풍의 군주 | 만뢰 | `jm_stormlord_4` | ④ | 88.2s/960 (설계 63/240) | mage:394 `sl_ult` | 하늘에 거대한 육망성 마법진이 펼쳐지고 번개 비가 쏟아진 뒤, 한가운데로 마지막 낙뢰가 떨어진… | 15/6 | raise@0 | +resistance | 89 / 39 · mc_ring×28, lt_bolt×25, lt_burst×24 · lightning_bolt×1 | ambient.weather.lightning.impact, ambient.weather.thunder 카메라 흔들림 | 72 |
| 63 | 무녀 | 부채 바람 | `j_priest_1` | ① | 10s/240 (설계 10/60) | msdata `도사_R_M` | 회오리 바람이 주변을 휩쓴다. | 4/4 | w3d_m_thrust@0 | 제자리 | 4 / 4 · mss_ef657e70fa×4 | mob.wither.shoot, mob.bat.takeoff | 3 |
| 64 | 무녀 | 풍신 결계 | `j_priest_2` | ② | 93.8s/720 (설계 75/180) | msdata `도사_SR_M` | 큰 바람 결계로 적을 밀어내고 지속 피해. | 5/5 | w3d_m_raise@0 | 제자리 | 8 / 4 · mss_68379591fd×3, mss_38823e42e1×3, mss_0d3b57444e×1 | mob.enderdragon.hit, mob.enderdragon.flap | 32 |
| 65 | 무녀 | 오방 표식 | `j_priest_3` | ③ | 67.6s/560 (설계 52/140) | msdata `도사_SL_M` | 다섯 방향 표식에서 바람 폭발이 이어진다. | 35/5 | w3d_m_upslash@0 | 제자리 | 101 / 31 · mss_a64951c5e0×30, mss_5fbb57dfd0×30, mss_43fd556d01×30 | mob.wither.shoot, mob.blaze.hit | 65 |
| 66 | 수호기사 | 총칼 사격 | `j_paladin_1` | ① | 12s/320 (설계 12/80) | msdata `총칼RCMulti2` | 적을 묶고 화염 탄을 쏜 뒤 붉은 고리로 돌진. | 25/4 | w3d_m_thrust@0 | KB×4(돌진 h2) TP×16 | 1521 / 451 · mss_ec8257b277×188, mss_7f3ce9d732×124, mss_7b8a0a7752×80 | mob.blaze.hit, mob.wither.shoot | 134 |
| 67 | 수호기사 | 악마 사냥 | `j_paladin_2` | ② | 62.5s/640 (설계 50/160) | msdata `총칼SRCmulti1` | 악마사냥꾼 데런의 기술. | 18/6 | w3d_m_raise@0 | 제자리 | 218 / 76 · mss_15cab2ae53×9, mss_89cf556a87×9, mss_3686461228×9 | random.explode, random.bow | 98 |
| 68 | 수호기사 | 검풍 돌진 | `j_paladin_3` | ③ | 50.7s/640 (설계 39/160) | msdata `총칼SLCMultiM` | 돌진 베기 3연 → 회오리로 띄우고 → 착지 폭발. | 10/4 | dash@0 | KB×4(돌진 h1,도약 v0.8) | 77 / 72 · mss_2489998fc1×12, mss_2bf0db9c7b×12, mss_414eb06d73×12 | mob.wither.shoot, mob.irongolem.hit | 20 |
| 69 | 궁수 | 관통 사격 | `j_archer_1` | ① | 5s/160 (설계 5/40) | spellbook:318 `pierce_arrow` | 초록·검정 궤적을 남기는 관통 화살 160% 피해. | 0/0 | w3d_bow_shot@0 | 제자리 | 44 / 19 · ms_ball×44 | random.bow | 51 |
| 70 | 궁수 | 화살비 | `j_archer_2` | ② | 21.9s/352 (설계 17.5/88) | spellbook:348 `arrow_rain` | 하늘에 고리를 그리고 화살이 3번 쏟아진다. 80%씩. | 9/3 | w3d_bow_up@0 | 제자리 | 37 / 26 · ms_curve×28, ms_star×9 | random.bowhit, random.bow | 28 |
| 71 | 궁수 | 후방 도약 사격 | `j_archer_3` | ③ | 15.2s/224 (설계 11.7/56) | spellbook:369 `back_shot` | 뒤로 뛰며 세 갈래 관통 화살 140%. | 0/0 | w3d_bow_shot@0 | KB×1(밀림 h0.8,도약 v0.5) +resistance | 28 / 28 · ms_ball×28 | random.bow | 12 |
| 72 | 성직자 | 치유의 빛 | `j_cleric_1` | ① | 15s/400 (설계 15/100) | spellbook:651 `heal` | 바닥 마법진과 별. 자신과 8블록 안 파티원 회복. | 0/0 | w3d_m_raise@0 | 제자리 | 20 / 20 · ms_curve×12, ms_star×4, ms_helix×4 | random.orb | 3 |
| 73 | 성직자 | 신성 강타 | `j_cleric_2` | ② | 12.5s/240 (설계 10/60) | spellbook:664 `smite` | 하늘의 빛줄기가 내리꽂혀 200% + 기절. | 2/2 | slash_down@0 | 제자리 | 7 / 7 · ms_curve×4, ms_star×3 | beacon.power | 4 |
| 74 | 성직자 | 수호의 빛 | `j_cleric_3` | ③ | 42.3s/320 (설계 32.5/80) | spellbook:679 `guard` | 파티원을 빛의 구로 감싸 피해 감소 + 흡수. | 0/0 | w3d_m_raise@0 | +resistance | 3 / 3 · ms_ball×2, ms_helix×1 | beacon.activate | 0 |
| 75 | 대주교 | 수류 법진 | `j_archbishop_1` | ① | 20s/640 (설계 20/160) | elements:157 `water_circle` | 물의 마법진과 물기둥. 안의 아군을 3번 회복. | 36/3 | raise@0 | 제자리 | 12 / 6 · vfx_sigil×4, vfx_ring×4, vfx_fountain×4 | bubble.upinside | 86 |
| 76 | 대주교 | 해일 법진 | `j_archbishop_2` | ② | 46.9s/880 (설계 37.5/220) | elements:189 `water_tide` | 바라본 곳에 큰 마법진, 잠시 뒤 분출해 적을 띄우고 아군을 회복. | 5/5 | raise@0 | 제자리 | 4 / 2 · vfx_sigil×1, vfx_ring×1, vfx_fountain×1 | beacon.power, bucket.empty_water | 26 |
| 77 | 대주교 | 와류 | `j_archbishop_3` | ③ | 30.4s/560 (설계 23.4/140) | elements:176 `water_vortex` | 소용돌이 물결로 주변 적을 끌어당기며 피해. | 20/4 | spin@0 | 제자리 | 3 / 3 · vfx_swirl×2, vfx_ring×1 | bucket.empty_water | 28 |
| 78 | 성전사 | 화염 선회 | `j_crusader_1` | ① | 8s/480 (설계 8/120) | elements:209 `fire_whirl` | 회전하는 불꽃 베기. 주변 적에게 화상. | 12/3 | spin@0 | 제자리 | 16 / 16 · vfx_swirl×8, vfx_ember×8 | mob.blaze.shoot | 16 |
| 79 | 성전사 | 작열 질주 | `j_crusader_2` | ② | 18.8s/560 (설계 15/140) | elements:223 `fire_dash` | 불티 궤적을 남기며 돌진, 지나간 적을 태운다. | 0/0 | dash@0 | KB×1(돌진 h2.2) | 17 / 17 · vfx_ember×8, vfx_flash×8, vfx_swirl×1 | mob.blaze.shoot | 10 |
| 80 | 성전사 | 업화 강림 | `j_crusader_3` | ③ | 37.2s/800 (설계 28.6/200) | elements:241 `fire_fall` | 뛰어올라 불꽃 소용돌이와 함께 내려찍는다. | 4/4 | raise@0 smash@6 | KB×1(밀림 h0.8,도약 v0.9) +resistance | 7 / 7 · vfx_ember×3, vfx_swirl×2, vfx_ring×1 | random.explode | 6 |
| 81 | 청룡의 창 | 유수 | `w_cr_1` | ① | 4s/40 | cheongryong:77 `flowingWater` | 앞으로 미끄러지며 몸을 감는 물살을 그린다. | 45/6 | dash@0 slash_down@1 slash@4 slash_down@7 slash@10 dash@12 … | KB×4(돌진 h1.2) +resistance | 105 / 48 · cr_cluster×65, cr_slash×20, cr_snow×20 · lightning_bolt×4 | item.trident.riptide_1, bucket.empty_water | 56 |
| 82 | 청룡의 창 | 와선창 | `w_cr_2` | ② | 20s/120 | cheongryong:132 `whirlpool` | 물살 회오리 돌진 → 좌우 반 바퀴(올려 베기) → 뛰어올라 공중 한 바퀴 → 땅에 내리꽂아 … | 16/6 | thrust@0 slash@7 w3d_m_upslash@12 spin@17 slash_down@23 thrust@33 | KB×18(돌진 h1.45) +resistance | 292 / 234 · cr_volt×188, cr_spear×36, cr_cluster×35 | item.trident.throw, item.trident.riptide_2 흔들림 | 39 |
| 83 | 청룡의 창 | 청룡 강림 | `w_cr_3` | ③ | 120s/320 | cheongryong:451 `dragon` | 거대한 먹구름 위에서 나타난 청룡이 아래를 한 바퀴 돌고 솟구쳤다가 내리꽂힌 뒤, 주변을 구속… | 28/6 | w3d_m_raise@0 | +resistance | 6224 / 912 · cr_line×3375, cr_volt×681, cr_body×611 · lightning_bolt×15 | ambient.weather.thunder, bucket.empty_water 흔들림 | 211 |
| 84 | 청룡의 창 | 천룡추 | `w_cr_4` | ④ | 90s/260 | cheongryong:804 `dragonDive` | 번개를 두르고 일직선으로 번개 돌진(뇌섬) → 대각 베기 두 번 · 한 바퀴 베기 · 올려 베… | 30/6 | iai_ready@0 iai_dash@20 slash@37 slash_down@44 spin@51 w3d_m_raise@59 … | KB×45(밀림 h0.95,도약 v1.25) TP×4 +resistance/levitation/slow_falling | 3272 / 931 · cr_bigbody×1584, cr_volt×1303, cr_cluster×83 | item.trident.riptide_1, random.fizz 카메라 흔들림 | 154 |
| 85 | 백호의 도끼 | 할퀴기 | `w_bh_1` | ① | 3s/35 | baekho:125 `scratch` | ↘ ↙ 로 엇갈려 할퀸 뒤, 앞으로 덮치며 거대한 다섯 줄 할퀴기. | 24/3 | slash@1 slash_down@6 smash@11 slash@13 slash_down@18 smash@23 … | KB×4(밀림 h0.7) +resistance | 120 / 57 · bh_cluster×96, bh_claw×16, bh_shock×4 | game.player.attack.strong, mob.ravager.bite 흔들림 | 50 |
| 86 | 백호의 도끼 | 질풍조 | `w_bh_2` | ② | 16s/100 | baekho:164 `rush` | 대시처럼 앞으로 질주하며 좌우로 연속 할퀴기, 마지막에 X자 할퀴기 폭발. | 6/3 | dash@0 slash@1 slash_down@3 slash@5 slash_down@7 slash@9 … | KB×7(돌진 h1.6) +resistance | 48 / 48 · bh_cluster×19, bh_boom×16, bh_claw×7 | mob.ravager.bite, mob.ravager.roar 흔들림 | 14 |
| 87 | 백호의 도끼 | 습격 | `w_bh_3` | ③ | 75s/200 | baekho:200 `ambush` | 살짝 도약했다 바로 내리꽂고, 주변 적마다 순간이동해 등 뒤에서 할퀸다. | 15/6 | w3d_m_raise@0 smash@8 slash@17 slash_down@21 slash@25 slash_down@29 … | KB×2(도약 v1.25,낙하 v-3) TP×6 +resistance | 257 / 131 · bh_line×81, bh_cluster×63, bh_boom×44 | random.explode, mob.ravager.bite 카메라 흔들림 | 52 |
| 88 | 백호의 도끼 | 천붕 | `w_bh_4` | ④ | 110s/300 | baekho:366 `apex` | 주변 사람·몹과 함께 솟구치면 거대한 백호가 나타나 할퀴고, 떨어지며 도끼를 내리찍어 땅을 가… | 11/6 | w3d_m_raise@0 smash@68 | KB×2(도약 v2.3,낙하 v-3) +resistance/levitation/slow_falling | 612 / 233 · bh_blob×360, bh_cluster×60, bh_line×36 | random.explode, mob.ravager.roar 카메라 흔들림 | 233 |
| 89 | 주작의 활 | 화시 | `w_jj_1` | ① | 0.35s/15 | jujak:439 `flameShot` | 불화살 → 맞히면 근접 폭발 불화살 세 발 → 또 맞히면 주작의 활로 2초 조준해 큰 불화살을… | 11/6 | w3d_bow_shot@0 | TP×14 +slow_falling/resistance | 242 / 175 · minecraft:basic_flame_particle×66, jj_trail×53, jj_ember×27 · jj_decoy×1 | note.pling, random.explode 카메라 흔들림 | 55 |
| 90 | 주작의 활 | 연사 | `w_jj_2` | ② | 18s/110 | jujak:528 `rapidFire` | 등에 3D 불 날개를 펼치며 뒤로 물러서면 등 뒤 양옆에 활 6개가 나타나 목표를 향해 세 번… | 58/4 | dash@0 w3d_bow_shot@10 | KB×1(돌진 h2.2,도약 v0.5) +resistance | 1434 / 567 · jj_feather×736, jj_trail×457, jj_ember×120 | random.fizz, random.explode 흔들림 | 76 |
| 91 | 주작의 활 | 비상 | `w_jj_3` | ③ | 80s/210 | jujak:665 `soar` | 뒤로 크게 도약해 공중에 멈춘 뒤 불 날개를 세 번 퍼덕여 불비를 내리고, 거대한 활을 소환해… | 33/6 | dash@0 | KB×42(돌진 h2,도약 v1.05) +resistance/slow_falling | 3154 / 1002 · jj_feather×2632, jj_trail×240, jj_ember×131 | mob.enderdragon.flap, firework.blast 카메라 흔들림 | 147 |
| 92 | 주작의 활 | 홍련군무 | `w_jj_4` | ④ | 110s/300 | jujak:920 `crimsonDance` | 큰 주작에 빙의해 한 바퀴 돌고 하늘 높이 비상 → 주작이 작은 주작 셋으로 쪼개져 하늘을 크… | 49/6 | dash@0 w3d_bow_up@37 slash@78 | KB×100(돌진 h2.2,도약 v2) TP×33 +resistance/invisibility/slow_falling | 12052 / 3090 · jj_feather×10440, jj_trail×746, jj_ember×555 | note.pling, mob.enderdragon.flap 카메라 흔들림 | 112 |
| 93 | 현무의 방패 | 귀갑타 | `w_hm_1` | ① | 0.35s/12 | hyeonmu:299 `bash` | 3타 콤보: 방패 밀치기 → 뱀 꼬리 휘두르기(독) → 내리찍어 균열·바위 기둥·띄우기. 현무… | 9/3 | slash@0 smash@8 slash@11 | KB×2(밀림 h0.7) | 90 / 90 · hm_scale×60, hm_shield×9, hm_glow×8 | random.anvil_land, item.shield.block 흔들림 | 14 |
| 94 | 현무의 방패 | 사신독굴 | `w_hm_2` | ② | 22s/100 | hyeonmu:361 `serpentDen` | 큰 뱀이 2.5초 동안 내 둘레를 돌며 닿는 적을 물어 튕기고 날아오는 투사체를 쳐낸 뒤, 땅… | 56/6 | w3d_m_raise@0 | +resistance | 1908 / 478 · hm_scale×1605, hm_glow×232, hm_rock×27 | mob.ravager.bite, mob.phantom.swoop | 170 |
| 95 | 현무의 방패 | 붕지 | `w_hm_3` | ③ | 90s/240 | hyeonmu:499 `earthbreak` | 거대한 방패를 내리찍어 앞으로 20칸 대지가 솟구치며 닿은 적을 모두 띄우고, 끝에서 흑요석빛… | 13/5 | w3d_m_raise@0 smash@8 | KB×2(도약 v0.6,낙하 v-1.4) +resistance | 686 / 359 · hm_scale×335, hm_spike×87, hm_glow×81 | random.anvil_land, dig.stone 흔들림 | 94 |
| 96 | 현무의 방패 | 천수진 | `w_hm_4` | ④ | 120s/320 | hyeonmu:627 `descent` | 방패를 박으면 발밑에 진이 그려지고 등 뒤로 거대한 현무 방패와 검은 뱀이 솟는다. 등껍질 파… | 96/6 | smash@0 | +resistance | 11599 / 2231 · hm_scale×9346, hm_glow×1011, hm_spike×398 | item.shield.block, ambient.weather.rain 흔들림 | 215 |
| 97 | 혼돈의 낫 | 낫 회전 돌진 | `w_hd_1` | ① | 2.5s/25 | fiends:83 `hd_spin+pre` | 낫이 몸 둘레를 보랏빛 불꽃과 함께 한 바퀴 돌며 베고, 이어서 앞으로 돌진하며 지나간 적을 … | 12/3 | spin@0 dash@9 spin@12 dash@21 spin@24 dash@33 … | KB×4(돌진 h2.6) | 268 / 129 · hd_scythe×208, hd_flame×52, hd_arc×8 | game.player.attack.sweep, mob.blaze.shoot | 51 |
| 98 | 혼돈의 낫 | 쇄박 | `w_hd_2` | ② | 18s/90 | fiends:134 `hd_hook+pre` | 조준한 적(24칸)의 둘레 허공에 혼돈의 연기 덩어리 넷이 피어오르고, 덩어리마다 사슬이 뻗어… | 3/1 | w3d_m_thrust@0 | 제자리 | 154 / 78 · hd_wire×72, hd_flame×35, hd_vortex×32 | mob.wither.shoot, item.armor.equip_chain | 46 |
| 99 | 혼돈의 낫 | 사신 강하 | `w_hd_4` | ④ | 100s/280 | fiends:449 `hd_reap` | 위에서 아래로 내리꽂힌다(아래를 보면 시선이 닿는 곳으로). 떨어지는 동안 손에 든 거대한 혼… | 8/4 | gear_launch@0 gear_drill@9 gear_slam@10 | KB×2(도약 v1.5,낙하 v-2.37) +resistance | 652 / 596 · hd_scythe×624, hd_burst×7, hd_flame×6 | item.trident.hit_ground, mob.phantom.swoop 흔들림 | 21 |
| 100 | 궁기의 쌍발톱 | 쌍조 연참 | `w_qq_1` | ① | 0.35s/15 | fiends:554 `qq_combo+pre` | 4타: 칠 때마다 짧게 돌진, 4타는 함께 솟구치는 올려 베기. 맞힌 적에게 표식. 활공 중 … | 8/2 | slash@0 slash_down@6 | KB×4(밀림 h0.85,도약 v0.75) | 12 / 12 · qq_burst×8, qq_claw×4 | game.player.attack.sweep, mob.cat.hiss | 8 |
| 101 | 궁기의 쌍발톱 | 흑익 활공 | `w_qq_2` | ② | 14s/70 | fiends:577 `qq_glide` | 날개를 펴고 3초 동안 보는 방향으로 활공. 활공 중 클릭하면 조준점으로 급강하해 할퀸다. | 0/0 | raise@0 | KB×56(밀림 h0.75,도약 v0.9) +slow_falling | 28 / 10 · qq_wing×28 | mob.enderdragon.flap | 60 |
| 102 | 궁기의 쌍발톱 | 표식 도약 | `w_qq_3` | ③ | 60s/140 | fiends:611 `qq_hop+pre` | 조준점에 가장 가까운 표식 적 뒤로 순간이동해 할퀸다. 1.5초 안에 다시 누르면 다음 표식으… | (시뮬 불가) 표식 적 1명×최대 4회 | 없음 | 회당 TP×1(표식 적 등 뒤) | 회당 qq_feather(n24)+할퀴기 | (코드) | 재입력 30틱 창 |
| 103 | 궁기의 쌍발톱 | 흉익 강림 | `w_qq_4` | ④ | 110s/300 | fiends:624 `qq_ult` | 하늘로 솟아 3초 동안 떠서 클릭마다 조준점에 깃털 탄막(6), 마지막에 조준점으로 내리꽂히며… | 3/3 | raise@0 slash_down@60 | KB×2(돌진 h3,도약 v1.4,낙하 v-2.4) +resistance/levitation/slow_falling | 30 / 10 · qq_wing×28, qq_claw×1, qq_burst×1 | mob.enderdragon.growl, random.explode 흔들림 | 64 |
| 104 | 도올의 대망치 | 분쇄 | `w_tw_1` | ① | 0.45s/15 | fiends:666 `tw_combo` | 3타: 휘두르기 둘 → 지면 강타. 공중에서 3타면 낙하 강타(더 큼). 달리거나 뛰어 쌓은 … | 8/2 | slash@0 smash@4 slash@7 | 제자리 | 9 / 9 · tw_crack×4, tw_spin×3, tw_ring×1 | random.anvil_land, random.explode 흔들림 | 9 |
| 105 | 도올의 대망치 | 멈추지 않는 돌진 | `w_tw_2` | ② | 15s/75 | fiends:685 `tw_charge+pre` | 1.5초 동안 시선 방향으로 돌진하며 앞의 적을 밀고 감. 벽에 막히면 큰 충격파, 다시 누르… | 5/4 | dash@0 | KB×5(돌진 h1.15) +resistance | 13 / 13 · tw_rock×6, tw_crack×6, tw_ring×1 | mob.ravager.roar, random.explode 흔들림 | 5 |
| 106 | 도올의 대망치 | 망치 투척 | `w_tw_3` | ③ | 60s/140 | fiends:726 `tw_throw+pre` | 망치가 회전하며 조준점까지 날아가 박힘. 3초 안에 다시 누르면 망치 쪽으로 끌려가 착지 강타… | 1/1 | shoot@0 | 제자리 | 3 / 3 · tw_spin×2, tw_rock×1 | item.trident.throw, random.anvil_land | 3 |
| 107 | 도올의 대망치 | 폭주 | `w_tw_4` | ④ | 110s/300 | fiends:742 `tw_ult` | 높이 뛰어 방향을 틀며 내려와 대지진. 이후 8초 동안 점프했다 착지할 때마다 지진. | 4/4 | raise@0 | KB×11(밀림 h0.5,도약 v1.6) +resistance/strength | 9 / 9 · tw_crack×6, tw_ring×2, tw_rock×1 | mob.ravager.roar, random.explode 흔들림 | 15 |
| 108 | 도철의 아가리 | 탐식 | `w_tt_1` | ① | 0.4s/15 | fiends:778 `tt_combo+pre` | 3타: 주먹마다 아가리가 덥석, 3타는 큰 아가리로 끌어당김. 맞힐 때마다 허기가 줄어듦. ④… | 6/3 | slash@0 smash@4 slash@6 | 제자리 | 10 / 10 · tt_burst×6, tt_jaw×4 | mob.ravager.bite | 8 |
| 109 | 도철의 아가리 | 집어삼키기 | `w_tt_2` | ② | 15s/75 | fiends:791 `tt_devour` | 아가리가 9칸 날아가 적을 물면 그 적에게 끌려가 세 번 물어뜯어 체력을 흡수하고 허기를 크게… | 3/1 | thrust@0 | TP×1 | 7 / 7 · tt_jaw×4, tt_burst×3 | mob.ravager.bite | 11 |
| 110 | 도철의 아가리 | 탐식 도약 | `w_tt_3` | ③ | 60s/140 | fiends:808 `tt_leap` | 조준점으로 크게 뛰어 착지하며 물어뜯는다. 적 바로 위에 착지하면 재사용 대기가 초기화된다. | 1/1 | raise@0 smash@8 | KB×1(밀림 h0.72,도약 v0.9) | 3 / 3 · tt_vortex×1, tt_jaw×1, tt_burst×1 | mob.enderdragon.flap, mob.ravager.bite 흔들림 | 8 |
| 111 | 도철의 아가리 | 현신 | `w_tt_4` | ④ | 110s/300 | fiends:843 `tt_ult` | 하늘에 거대한 도철 가면, 소용돌이가 주변을 빨아들인다. 3초 동안 클릭 연타로 씹고(최대 1… | 4/4 | raise@0 | +resistance | 4 / 2 · tt_mask×1, tt_vortex×1, tt_jaw×1 | mob.wither.spawn, mob.ravager.bite 흔들림 | 70 |
| 112 | 흑룡의 검 | 용조 연참 | `w_hr_1` | ① | 0.35s/8 | heukryong:248 `hr_combo+pre` | 4타: 칠 때마다 시선 쪽으로 빠르게 크게 돌진하며 벤다(공중이면 위아래도). 화려한 검기 +… | 21/5 | slash@0 slash_down@4 slash@8 spin@12 | KB×12(돌진 h2.21,도약 v0.94) | 506 / 327 · hrd_line×300, hrd_body×60, hrd_glow×30 | game.player.attack.sweep, item.trident.throw | 24 |
| 113 | 흑룡의 검 | 비행 | `w_hr_2` | ② | 20s/120 | heukryong:288 `hr_fly` | 흑룡을 불러 등에 올라타 4초 동안 시선으로 조종하며 난다(빠르게 선회 · 벽 · 땅은 타고 … | 3/3 | 없음 | KB×2(밀림 h0.5,도약 v0.9) TP×108 | 4053 / 764 · hrd_line×2895, hrd_body×540, hrd_glow×270 | mob.enderdragon.growl, mob.enderdragon.flap 카메라 흔들림 | 110 |
| 114 | 흑룡의 검 | 천쇄 | `w_hr_3` | ③ | 25s/160 | heukryong:280 `hr_odm+pre` | 사슬 입체 기동(벽 · 나무 · 지형 · 적에 자동으로 박혀 휘돌아 날아감) + 등에 흑룡 날… | 1/1 | gear_fire@0 gear_hook_l@0 gear_arc_l@3 gear_launch@14 | KB×14(돌진 h1.67,도약 v0.69) | 8986 / 754 · hrd_line×6525, hrd_body×1200, hrd_glow×600 | item.armor.equip_chain, random.bow 카메라 흔들림 | 240 |
| 115 | 흑룡의 검 | 결계 「용린옥」 | `w_hr_4` | ④ | 120s/300 | heukryong:391 `hr_domain+pre` | 칼을 땅에 꽂아 반지름 14칸(용맥 5단 18칸)에 흑요석 비늘 돔을 땅에서 솟아 닫는다. 바… | 6/6 | smash@0 | +speed | 6199 / 769 · hrd_line×4409, hrd_body×815, hrd_glow×407 | mob.enderdragon.growl, ambient.weather.thunder 흔들림 | 173 |
| 116 | 렉스·발뭉 | 피의 베기 | `w_rx_bal_1` | ① | 0.5s/12 | rex_skills:479 `bal1` | 피빛 초승달에 금빛 날 끝. 벤 적마다 체력 1% 회복 (피의 계약 중엔 금빛 검기가 날아감)… | 12/3 | slash@0 | 제자리 | 32 / 32 · rx_burst×12, rx_beam×12, rx_arc×8 | game.player.attack.sweep | 3 |
| 117 | 렉스·발뭉 | 용살 일격 | `w_rx_bal_2` | ② | 16s/90 | rex_skills:495 `bal2` | 뛰어오르면 등 뒤로 거대한 금빛 유령 검이 떠올라 함께 내리찍고, 땅에 용 해골 문양 · 금빛… | 4/4 | smash@0 | KB×1(밀림 h0.9) | 24 / 24 · rx_box×7, rx_burst×6, rx_beam×5 | random.explode 흔들림 | 10 |
| 118 | 렉스·발뭉 | 피의 계약 | `w_rx_bal_3` | ③ | 70s/180 | rex_skills:519 `bal3` | 체력 12%를 바쳐 머리 위에 피의 용 해골이 떠오른다. 8초 동안 힘 II · 저항 I, 피… | 0/0 | cast@0 | +strength/resistance | 21 / 21 · rx_burst×7, rx_box×6, rx_beam×6 | mob.wither.ambient | 16 |
| 119 | 렉스·바다의 창 | 조류 찌르기 | `w_rx_tri_1` | ① | 0.5s/12 | rex_skills:171 `tri1` | 앞으로 7칸 물줄기처럼 꿰뚫는다 (인어의 반지: 끝에서 물방울이 터짐). | 8/2 | thrust@0 | 제자리 | 20 / 20 · rx_beam×8, rx_burst×8, rx_shard×4 | item.trident.throw, bucket.empty_water | 3 |
| 120 | 렉스·바다의 창 | 조류 돌진 | `w_rx_tri_2` | ② | 18s/100 | rex_skills:182 `tri2` | 물살을 두르고 돌진한 뒤 한 바퀴 돌며 해일 → 둘레 여섯 물기둥. 밀어내고 느리게 한다 (인… | 5/4 | dash@0 spin@6 | KB×4(돌진 h1.2) | 23 / 23 · rx_column×6, rx_burst×5, rx_spiral×4 | item.trident.riptide_2, item.trident.riptide_3 흔들림 | 11 |
| 121 | 렉스·바다의 창 | 바다뱀의 노래 | `w_rx_tri_3` | ③ | 60s/160 | rex_skills:209 `tri3` | 바다뱀이 솟아 나를 감아 오른 뒤 앞으로 내리꽂혀 파도를 일으킨다. 재생 II · 돌고래의 가… | 0/0 | cast@0 | 제자리 | 508 / 290 · rx_tube×260, rx_shard×104, rx_box×70 | mob.guardian.ambient, item.trident.return 흔들림 | 35 |
| 122 | 렉스·악몽 | 악몽 베기 | `w_rx_nm_1` | ① | 0.5s/12 | rex_skills:235 `nm1` | 핏빛으로 베고 나약함, 곧이어 그림자 잔상이 한 번 더 벤다. | 24/3 | slash@0 | 제자리 | 32 / 32 · rx_burst×24, rx_arc×8 | mob.phantom.bite | 12 |
| 123 | 렉스·악몽 | 공포의 그림자 | `w_rx_nm_2` | ② | 18s/100 | rex_skills:246 `nm2` | 핏빛 눈 여섯 쌍이 어둠 속에서 돌며 조여들어 둘레 7칸 적을 끌어당기고, 원혼이 터져 공포에… | 8/4 | cast@0 | 제자리 | 103 / 103 · rx_burst×81, rx_mote×19, rx_sigil×1 | mob.wither.spawn, mob.phantom.swoop 흔들림 | 12 |
| 124 | 렉스·악몽 | 악몽의 문 | `w_rx_nm_3` | ③ | 40s/150 | rex_skills:271 `nm3` | 물러서며 그림자 틈을 열어 원혼을 날리고, 바라본 적의 등 뒤로 건너가 엇갈려 두 번 · 내려… | 3/1 | slash@6 slash_down@12 | KB×1(밀림 h0.6) TP×1 | 87 / 87 · rx_tube×42, rx_burst×22, rx_box×18 | game.player.attack.sweep, mob.endermen.portal 흔들림 | 12 |
| 125 | 렉스·심판의 지팡이 | 심판의 별 | `w_rx_js_1` | ① | 0.6s/14 | rex_skills:293 `js1` | 보랏빛 별을 날려 처음 맞은 적에게 꽂는다 (언데드에게 더). | 4/1 | cast@0 | 제자리 | 24 / 24 · rx_burst×16, rx_mote×4, rx_ring×4 | random.orb | 8 |
| 126 | 렉스·심판의 지팡이 | 성스러운 사슬 | `w_rx_js_2` | ② | 14s/90 | rex_skills:303 `js2` | 한 걸음 물러서며 10칸 안 가까운 적 넷을 차례로 빛의 사슬로 이어 묶는다. | 4/4 | cast@0 | KB×1(밀림 h0.5) | 16 / 16 · rx_beam×4, rx_bolt×4, rx_sigil×4 | block.bell.hit | 13 |
| 127 | 렉스·심판의 지팡이 | 별의 심판 | `w_rx_js_3` | ③ | 50s/170 | rex_skills:323 `js3` | 떠올라 하늘에 별 일곱의 별자리를 그리고, 봉인 문양이 내려와 빛기둥과 별비가 쏟아진다. | 4/4 | cast@0 | KB×1(도약 v0.45) +slow_falling | 28 / 18 · rx_burst×11, rx_beam×7, rx_sigil×6 | random.orb, beacon.power 흔들림 | 30 |
| 128 | 렉스·레비아탄 | 독니 베기 | `w_rx_lv_1` | ① | 0.5s/12 | rex_skills:351 `lv1` | 엇갈리는 두 독니로 베고 독을 건다. | 12/3 | slash@0 | 제자리 | 24 / 24 · rx_burst×12, rx_arc×8, rx_mote×4 | mob.guardian.attack | 8 |
| 129 | 렉스·레비아탄 | 바다뱀 물기 | `w_rx_lv_2` | ② | 16s/90 | rex_skills:359 `lv2` | 심연 뱀의 몸을 두르고 덮쳐 위아래 턱으로 물고 강한 독. | 2/2 | dash@0 | KB×1(돌진 h1) | 73 / 73 · rx_tube×35, rx_burst×18, rx_box×16 | mob.guardian.flop, mob.guardian.attack 흔들림 | 8 |
| 130 | 렉스·레비아탄 | 레비아탄 강림 | `w_rx_lv_3` | ③ | 55s/170 | rex_skills:376 `lv3` | 앞에 검은 물 고리를 열면 레비아탄이 솟아올라 크게 휘었다가 내리꽂혀 문다 (독 · 시듦 · … | 10/4 | cast@0 | 제자리 | 512 / 363 · rx_tube×273, rx_shard×97, rx_burst×72 | mob.elderguardian.curse, mob.guardian.flop 흔들림 | 41 |
| 131 | 렉스·심판의 망치 | 심판의 일격 | `w_rx_jh_1` | ① | 0.6s/12 | rex_skills:411 `jh1` | 앞을 내리쳐 땅을 가른다. | 8/2 | smash@0 | 제자리 | 28 / 28 · rx_beam×12, rx_burst×8, rx_arc×4 | random.anvil_land | 12 |
| 132 | 렉스·심판의 망치 | 성광 진동 | `w_rx_jh_2` | ② | 18s/110 | rex_skills:423 `jh2` | 뛰어올라 내리찍어 세 겹 충격파. 둘레 적을 느리게 하고 아군은 재생. | 9/4 | smash@0 | KB×1(도약 v0.5) | 13 / 13 · rx_burst×9, rx_ring×3, rx_sigil×1 | block.bell.hit 흔들림 | 16 |
| 133 | 렉스·심판의 망치 | 최후의 심판 | `w_rx_jh_3` | ③ | 70s/200 | rex_skills:439 `jh3` | 먹구름에 번개를 모으면 하늘에서 거대한 빛의 망치가 내려와 앞을 내려찍고, 둘레 적 다섯에 번… | 8/4 | cast@0 | KB×1(도약 v0.7) +strength | 51 / 37 · rx_box×18, rx_burst×12, rx_bolt×10 | ambient.weather.thunder, ambient.weather.lightning.impact 흔들림 | 22 |
| 134 | 렉스·얼음의 창 | 빙결 찌르기 | `w_rx_ic_1` | ① | 0.5s/12 | rex_skills:534 `ic1` | 앞으로 7칸 얼음 바늘로 꿰뚫고 느리게 한다. | 8/2 | thrust@0 | 제자리 | 20 / 20 · rx_burst×8, rx_beam×4, rx_shard×4 | random.glass | 3 |
| 135 | 렉스·얼음의 창 | 서리 폭발 | `w_rx_ic_2` | ② | 18s/100 | rex_skills:544 `ic2` | 한 바퀴 돌며 둘레 6칸에 얼음 조각이 솟아 구속 V 2초. | 4/4 | spin@0 | 제자리 | 9 / 9 · rx_burst×4, rx_arc×1, rx_sigil×1 | random.glass, block.amethyst_block.break | 3 |
| 136 | 렉스·얼음의 창 | 얼음 감옥 | `w_rx_ic_3` | ③ | 50s/160 | rex_skills:557 `ic3` | 서리 용이 날아올라 바라본 곳을 감아 내려오며 얼음 창 비 → 얼음 벽으로 가둬 3초 기절, … | 6/3 | thrust@0 | 제자리 | 405 / 275 · rx_tube×185, rx_shard×84, rx_burst×59 | block.amethyst_block.place, block.amethyst_block.break | 86 |


#### 2.1 갈래별 요약

- **전사 계열 17개**(`warrior.js`)
  - 연출이 가장 절제됐다. 시전당 이미터 3~77개, 대부분 1~2클립이다.
  - 도약형(대지 강타, 혈열 강타, 낙룡 강하)만 `raise → smash` 두 클립에 수직 넉백 두 번(위 0.55~1.35 → 아래 −1.2~−2)으로 **몸이 실제로 뜨고 떨어진다**.
  - 월하 일섬(`jw_sword_emperor_4`)만 전용 클립 `iai_ready`(1.15초) → `iai_dash`를 쓰고, 화면 페이드와 하늘 연출이 있다.
  - 분노 계열 버프 2개(분노 폭주, 용린 폭주)는 판정이 없다. `raise` 한 번 + 파티클 14~18개 + 힘·속도 효과가 전부다.
- **마법사 계열 17개**(`mage.js`)
  - 모두 "마법진 캐스터"다. 몸 동작은 `cast/raise/shoot`(근접 3D 도구면 `w3d_m_thrust/raise`) 1개다. **이동은 순간이동(`mg_blink`) 하나뿐**이다.
  - `mc_ring/mc_poly/mc_rune` 마법진이 모든 스킬에 깔린다. 시전당 이미터 7~89개다.
  - 하늘 마법진형(삼위 마법진, 천체 붕괴, 만뢰, 폭풍 영역)은 72틱 동안 이어지고 카메라 페이드를 쓴다.
- **히든 4직업 16개**(`reaper.js`, `hidden_jobs.js`)
  - 이동기 3개(망령 행진 TP×3, 공허 돌진 TP×1, 되감기 TP×1)는 **모션 클립 없이 텔레포트만** 한다.
  - 심연화(`jh_abyss_4`)는 172틱 동안 등에 촉수 날개 `ab_tendril`을 120번 다시 그린다.
- **MagicSpells 18개**(`msrun.js`)
  - 동작은 `jobs.js`에 적힌 `anim` 하나뿐이다. 클립은 0.4~0.7초인데 효과는 0~316틱 동안 이어진다.
  - 이동은 원본 `LeapSpell`과 `ShadowstepSpell`이 넉백과 텔레포트로 한다(빙결 질주 KB×6, 총칼 사격 TP×16).
  - 이 18개가 남긴 유일한 시각 자료는 `mss_<해시>` 파티클 610종이다.
- **spellbook·elements 12개**
  - 1차 궁수·성직자와 대주교·성전사다. 가장 단순하다(이미터 3~44개).
  - 궁수 관통 사격·후방 도약 사격은 시뮬에서 0타였다. 4장 W7 참고.
- **사신수 16개**(청룡·백호·주작·현무)
  - 연출 규모가 다른 차원이다. 시전당 이미터 수백~1.2만, 입자 n 합 수만~47만이다.
  - 몸 동작은 일반 클립을 틱마다 바꿔 끼워 만든다(와선창 6클립/39틱, 천룡추 10클립/154틱).
  - 비행·도약은 넉백 연타(주작 군무 KB×100, 천룡추 KB×45)와 텔레포트로 한다.
- **사흉 15개**(`fiends.js`: 혼돈·궁기·도올·도철)
  - 파티클이 적다. 궁기·도올·도철은 시전당 이미터 3~30개다.
  - 혼돈 ④ 사신 강하만 `gear_launch → gear_drill → gear_slam` 전용 ODM 클립을 쓴다.
- **흑룡 4개**(`heukryong.js`)
  - ②~④는 "흑룡"을 `hrd_line/hrd_body/hrd_head` 파티클 사슬로 매 틱 다시 그린다. 시전당 이미터 4천~9천이다.
  - ② 비행은 클립 없이 **108틱 동안 매 틱 텔레포트**로 몸을 용 위에 붙인다.
- **렉스 명작 21개**(`rex_skills.js`)
  - ①은 거의 같은 틀이다(클립 1개 + 이미터 20~32개).
  - ③ 소환형(바다뱀, 레비아탄, 얼음 감옥)은 `creature()`로 마디 생물을 매 틱 다시 그린다(이미터 400~500개).

#### 2.2 합계

| 항목 | 개수 | 비고 |
|---|---|---|
| 스킬 | **136** | 직업 80(1차 12 · 2차 24 · 3차 28 · 히든 16), 무기 56(사신수 16 · 흑룡 4 · 사흉 15 · 렉스 21). `arcania_overhaul.md` 6장의 136과 같다 |
| 엔진 | wr 손코딩 50 · MagicSpells 18 · spellbook/elements 12 · 무기 손코딩 56 | |
| 플레이어 클립을 하나라도 재생 | 131 | 시뮬 130 + 코드상 `jh_chrono_3` |
| **그 스킬 전용 클립** | **4** | `jw_sword_emperor_4`·`w_cr_4`(`iai_ready/iai_dash`, 둘이 공유), `w_hd_4`·`w_hr_3`(`gear_*`) |
| 범용 클립만 사용 | 127 | 범용 10종 `slash, slash_down, spin, thrust, smash, dash, shoot, shoot_up, cast, raise` + 3D 무기용 바뀐 이름 7종 |
| 클립 없음 | 5 | `jr_soul_reaper_3`, `jh_abyss_3`, `jm_mage_3`, `w_qq_3`(텔레포트만), `w_hr_2`(매 틱 텔레포트) |
| 몸을 실제로 움직임(넉백/텔레포트) | 54 | 시뮬 52 + `jh_chrono_3`·`w_qq_3`. 텔레포트를 쓰는 스킬 14 |
| **클립 1개 + 파티클뿐**(몸 이동 없음) | **71** | 절반 이상이 "팔 한 번 + 파티클" |
| 화면 흔들림 / 카메라 조작 | 53 / 13 | 카메라: 월하 일섬, 영혼 수확, 천체 붕괴, 뇌신포, 만뢰, 천룡추, 습격, 천붕, 화시, 비상, 홍련군무, 흑룡 비행, 천쇄 |
| 시전당 이미터 1,000개 이상 | 11 | 모두 사신수·흑룡과 총칼 사격(`j_paladin_1`) |
| 초당 이미터 200개 이상 | 19 | 4장 W3 |
| 136개 전부 1번씩의 이미터 합 | 69,780 | 사신수 16개가 42,095(60%), 흑룡 4개가 19,744(28%) — 둘을 합친 20개가 88% |

---
### 3. 플레이어 애니메이션 목록

#### 3.1 `rp/animations/rpg_player.animation.json` — 스킬 클립 39개 (스크립트 `playAnimation`으로만 재생)

- 모든 클립: `loop` 없음(1회), `override_previous_animation` 없음 → **바닐라 팔·다리 애니메이션 위에 회전 값이 더해진다**. `player.entity.json`에 등록되지 않았다(`playAnimation`은 등록 없이 재생 가능).
- 재생: `M.anim`/`skills.anim` → `animation.rpg.<이름>`, blendOut 0.15초(`ms.js:187-193`). 컨트롤러·molang 조건은 없다. 새 호출이 앞 클립을 덮는다.
- 채널: 전부 rotation이다. `waist`는 position(이아이·gear_roll/slam), `thrust`의 `rightArm`도 position이다. `w3d_*`는 `rightItem` rotation을 더한다.

| 클립 | 길이(초) | 뼈 | 스킬 수(136개 시뮬) | 비고 |
|---|---|---|---|---|
| `slash` | 0.42 | rightArm, body, leftArm | 24 | 예: jw_warrior_1, jw_swordmaster_1, jw_sword_emperor_1 … |
| `slash_down` | 0.5 | rightArm, leftArm, body | 15 | 예: jw_swordmaster_1, jw_sword_emperor_1, jw_destroyer_1 … |
| `spin` | 0.5 | body, rightArm, leftArm | 15 | 예: jw_swordmaster_3, jw_sword_emperor_3, jw_berserker_1 … |
| `thrust` | 0.4 | rightArm, body | 7 | 예: j_hunter_1, j_hunter_2, w_cr_2 … |
| `smash` | 0.6 | rightArm, leftArm, body, rightLeg | 21 | 예: jw_warrior_3, jw_berserker_3, jw_destroyer_3 … |
| `dash` | 0.45 | body, rightArm, leftArm, rightLeg, leftLeg | 15 | 예: jw_warrior_2, jw_swordmaster_2, jw_sword_emperor_2 … |
| `shoot` | 0.5 | leftArm, rightArm, body | 3 | 예: jm_stormlord_1, jm_stormlord_3, w_tw_3 |
| `shoot_up` | 0.55 | leftArm, rightArm, body | 1 | 예: jh_spirit_2 |
| `cast` | 0.55 | rightArm, leftArm, body | 12 | 예: jh_chrono_2, jh_spirit_1, jm_archmage_1 … |
| `raise` | 0.7 | rightArm, leftArm, head, body | 16 | 예: jh_chrono_4, jh_spirit_3, jh_spirit_4 … |
| `iai_ready` | 1.15 | waist, body, head, rightArm, leftArm, rightLeg, leftLeg | 2 | 예: jw_sword_emperor_4, w_cr_4 |
| `iai_dash` | 0.6 | waist, body, head, rightArm, leftArm, rightLeg, leftLeg | 2 | 예: jw_sword_emperor_4, w_cr_4 |
| `bow_draw` | 2.5 | leftArm, rightArm, body, head | 0 | `jujak.js:244`만 부르는데, 주작의 활을 든 상태라 `w3d_bow_shot`으로 바뀜 → **플레이어에게는 사실상 미사용** |
| `reload` | 3.0 | rightArm, leftArm, head, body | 0 | `jujak.js:423` → `w3d_bow_nock`으로 바뀜 → 사실상 미사용 |
| `bow_hold` | 1.1 | leftArm, rightArm, body, head | 0 | `jujak.js:279` → `w3d_bow_hold`로 바뀜 → 사실상 미사용 |
| `gear_fire` | 0.3 | leftArm, rightArm, body, head | 1 | 예: w_hr_3 |
| `gear_swing` | 0.8 | leftArm, rightArm, body, rightLeg, leftLeg, head | 0 | **미사용** |
| `gear_launch` | 0.45 | body, head, rightArm, leftArm, rightLeg, leftLeg | 2 | 예: w_hd_4, w_hr_3 |
| `gear_kick` | 0.35 | rightLeg, leftLeg, body, rightArm, leftArm | 0 | 흑룡 천쇄/혼돈 기동 입력 중(`fiends.js` ODM) |
| `gear_spin` | 0.35 | body, rightArm, leftArm, rightLeg, leftLeg | 0 | ODM 입력 중 |
| `gear_roll` | 0.55 | waist, body, head, rightArm, leftArm, rightLeg, leftLeg | 0 | ODM 입력 중 |
| `gear_orbit` | 0.8 | body, head, rightArm, leftArm, rightLeg, leftLeg | 0 | **미사용** |
| `gear_orbit_l` | 0.8 | body, head, leftArm, rightArm, rightLeg, leftLeg | 0 | **미사용** |
| `gear_drill` | 0.3 | body, rightArm, leftArm, rightLeg, leftLeg, head | 1 | 예: w_hd_4 |
| `gear_slam` | 0.7 | waist, body, rightArm, leftArm, rightLeg, leftLeg, head | 1 | 예: w_hd_4 |
| `gear_torpedo` | 0.8 | body, head, rightArm, leftArm, rightLeg, leftLeg | 0 | **미사용** |
| `gear_fall` | 0.8 | body, rightArm, leftArm, rightLeg, leftLeg | 0 | ODM 입력 중 |
| `gear_hook_l` | 0.3 | leftArm, rightArm, body | 1 | 예: w_hr_3 |
| `gear_hook_r` | 0.3 | rightArm, leftArm, body | 0 | ODM 입력 중 |
| `gear_arc_l` | 0.75 | body, head, leftArm, rightArm, rightLeg, leftLeg | 1 | 예: w_hr_3 |
| `gear_arc_r` | 0.75 | body, head, rightArm, leftArm, rightLeg, leftLeg | 0 | ODM 입력 중 |
| `gear_leap` | 0.5 | body, rightArm, leftArm, rightLeg, leftLeg, head | 0 | ODM 입력 중 |
| `w3d_bow_nock` | 0.6 | rightArm, rightItem, leftArm, body | 0 | 주작 활 장전(`reload`가 바뀐 이름) |
| `w3d_bow_shot` | 0.5 | rightArm, rightItem, leftArm, body, head | 6 | 예: j_sniper_1, j_hawkeye_1, j_archer_1 … |
| `w3d_bow_up` | 0.55 | rightArm, rightItem, leftArm, body | 6 | 예: j_sniper_2, j_hawkeye_2, j_hawkeye_3 … |
| `w3d_bow_hold` | 1.1 | rightArm, rightItem, leftArm, body | 0 | 주작 3단 조준 유지(`bow_hold`가 바뀐 이름) |
| `w3d_m_thrust` | 0.45 | rightArm, rightItem, body, leftArm | 9 | 예: jr_soul_reaper_2, jh_abyss_2, jm_mage_1 … |
| `w3d_m_upslash` | 0.45 | rightArm, rightItem, body | 2 | 예: j_priest_3, w_cr_2 |
| `w3d_m_raise` | 0.6 | rightArm, rightItem, leftArm, body | 22 | 예: jw_warrior_3, jw_berserker_2, jw_berserker_3 … |

#### 3.2 `rp/animations/rpg_w3d_moves.animation.json` — 3D 무기 자세·기본 공격 (클립 89개 = 자세·공격 56 + 1인칭 31 + 기타 2, 스킬 아님)

이 파일의 클립은 **스킬이 아니라 "3D 무기를 들었을 때의 서 있는 자세와 좌클릭 기본 공격"**이다. `rp/entity/player.entity.json`의 `animate`가 아이템 이름 조건으로 컨트롤러를 켠다(65개 항목).

| 계열 | 클립 | 길이 / loop | 뼈 | 쓰는 무기(컨트롤러 `controller.animation.rpg_w3d.*`) |
|---|---|---|---|---|
| `reap` | stance_up, atk1~3, atk1b~3b | stance 2.0 loop / atk 0.3 + 회수 0.14 `hold_on_last_frame` | body, head, leftArm, rightArm, rightItem (+atk3 waist) | 혼돈의 낫, jt_soul_reaper |
| `thrust` | 같은 구성 | 〃 | 〃 + root(position) | 청룡의 창, jt_mage, jt_stormcaller, 렉스 바다의 창·얼음의 창·심판의 지팡이 |
| `chop` | 같은 구성 | 〃 | body, arms, rightItem, waist | 흑룡의 검, 백호의 도끼, jt_warrior/swordmaster/berserker/paladin/sword_emperor/abyss_knight/destroyer, training_sword, 렉스 심판의 망치·악몽·레비아탄·발뭉 |
| `bow` | 같은 구성 | 〃 | body, head, arms, rightItem | 주작의 활, jt_archer/hunter/sniper/beastlord/hawkeye |
| `tome` | 같은 구성 | 〃 | body, arms, rightItem (+root/waist) | jt_cleric, jt_elementalist, jt_priest |
| `bash` | 같은 구성 + guard(loop), guard_in 0.08 | 〃 | body, arms, rightItem(rot+pos) | 현무의 방패. `q.is_using_item` → guard |
| 1인칭 `fp_<무기>` | 31개 | loop | `rpg_w3d`, `rpg_w3d_tilt`, `rpg_w3d_spin` (무기 모델 안의 뼈) | `variable.is_first_person && 아이템 이름` |
| `vswing`, `hit_swing` | 2개 | loop / 0.28 | rightArm, body | **미사용**(`rpgw_vswing`은 등록만 되고 animate에 없음, `hit_swing`은 등록조차 없음) |

- 컨트롤러 상태(`rpg_w3d.animation_controllers.json`)
  - 흐름: `default → idle(stance_up) → atk1 → atk1b → atk2 → atk2b → atk3 → atk3b → atk1 …`
  - 전환 조건: `!v.rpg_fr && v.rpg_atk`. `v.rpg_atk = variable.attack_time > 0`, `v.rpg_fr`는 1인칭·탑승·수면·수영·활공이다.
  - 즉 **바닐라 좌클릭 휘두르기(attack_time)를 3단 콤보 자세로 바꾼다**.
- **등록됐지만 쓰이지 않는 클립 13개**
  - 6계열 × (`stance_down`, `walk_down`) = 12개. 걷기 하체 클립이 있지만 어떤 상태에도 들어 있지 않다.
  - 여기에 `rpgw_vswing` 1개.
- 3D 무기 모델(`rp/models/entity/rpg_w3d_*.geo.json` 32개)
  - 아이템 attachable(`rp/attachables/*.json` 40개)은 `geometry.rpg_w3d_empty`(빈 모델)다.
  - 실제 무기는 **플레이어 엔티티의 추가 geometry**로, 아이템 이름 조건 render controller로 그린다.
  - 모델마다 `root>waist>body>rightArm>rightItem>rpg_w3d>rpg_w3d_tilt>rpg_w3d_spin` 뼈 사슬을 따로 가지고 있어, 플레이어 애니메이션이 같은 이름의 뼈를 움직이면 따라간다.
  - 큐브 수: 흑룡의 검 1,894, 주작의 활 1,681, 청룡의 창 1,460, 렉스 무기 1,318~1,437. 1차 도구는 10~114다.
- 3D 모델이 없는 도구·무기: `jt_archmage`, `jt_stormlord`, `jt_chronomancer`, `jt_spirit_shepherd`, `jt_archbishop`, `jt_crusader`, 궁기의 쌍발톱, 도올의 대망치, 도철의 아가리. 일반 아이템 그림으로 나온다.

#### 3.3 Bladework와 겹치는 곳

Bladework 쪽 사실(`/home/user/Ya/bladework/RP`)
- `entity/player.entity.json`도 `minecraft:player` 클라이언트 엔티티를 **통째로 다시 정의**한다.
  - geometry `bw` = `geometry.bw.player`(`models/entity/bw_player.geo.json`)를 쓴다.
  - render controller는 `variable.bw_plain`(Bladework 무기를 들지 않음)으로 바닐라와 `controller.render.bw.*`를 나눈다.
- `geometry.bw.player`의 뼈: `bw_fp > root > waist > body > (head, rightArm > rightForearm > rightItem, leftArm > leftForearm > leftItem)`, `root > rightLeg > rightShin`. **`rightItem`이 팔꿈치 아래(`rightForearm`)에 붙어 있다.**
- 동작 재생: `BP/scripts/living.js:14-16`이 `player.playAnimation("animation.bw.<클래스>.<동작>")`를 부르고, `animation.bw.none`으로 해제한다. 클립(예: `animation.bw.sword.c1` 0.6초)은 `loop: true`, `override_previous_animation: true`이고, body·팔·rightItem·다리·전완·정강이·root를 모두 움직인다.

| 겹침 | Arcania | Bladework | 영향 |
|---|---|---|---|
| **엔티티 파일** | `rp/entity/player.entity.json`: 텍스처·geometry 32개 추가, animate 65개, render controller 37개, pre_animation `v.rpg_w/v.rpg_fr/v.rpg_atk` | 같은 파일 경로·식별자 | 팩 순서상 **하나만 이긴다**. 둘을 손으로 합쳐야 한다 |
| **스크립트 클립** | `animation.rpg.*` 39개, `playAnimation` 기본 컨트롤러 | `animation.bw.*` 211개, 같은 방식 | 같은 런타임 슬롯을 쓰므로 **나중 호출이 앞 동작을 지운다**. 원본 스킬이 `anim()`을 틱마다 연달아 부르는 곳(와선창·천룡추·백호 ①)은 BW 자세를 계속 끊는다 |
| **뼈 겹침(3인칭)** | `rightArm, leftArm, body, head, rightLeg, leftLeg, waist(pos), rightItem` | `body, rightArm, leftArm, rightItem, rightLeg, leftLeg, root, +전완·정강이` | rightArm·leftArm·body·다리·rightItem이 전부 겹친다. Arcania 클립은 override가 없어 **BW 자세 위에 회전이 더해진다**(예: `smash` 0.6초 동안 팔이 BW 자세 + 내려찍기 각도) |
| **기본 공격 자세** | `rpgw_ctrl_*`(아이템 이름이 `jt_*`, 사신수 무기 등일 때 attack_time으로 3단) | BW 콤보 클립 | 원본 아이템 id를 BW 무기로 쓰면(6.0.1 결정: id 유지) **두 체계가 같은 클릭에 동시에 반응한다**. `rpgw_ctrl_*` 조건을 끄거나 animate에서 빼야 한다 |
| **3D 무기 모델 위치** | 무기 뼈 사슬이 `rightArm > rightItem` | `rightArm > rightForearm > rightItem` | BW 전완 굽힘이 원본 무기 모델에 전달되지 않는다. 원본 모델을 그대로 붙이면 **팔꿈치를 굽힐 때 무기가 손에서 떨어져 보인다** |
| **1인칭** | `rpgw_fp_*`가 무기 모델 뼈(`rpg_w3d*`)를 움직이고, render controller가 1인칭에서도 3D 모델을 그림(조건이 `!map_face_icon`뿐) | `bw_fp_body` + `controller.render.bw.first_person_body`(1인칭 몸 렌더) | 1인칭에서 원본 3D 모델과 BW 1인칭 몸이 함께 그려진다 |
| **pre_animation 변수** | `v.rpg_w`, `v.rpg_fr`, `v.rpg_atk` | `variable.bw_fp`, `variable.bw_plain` | 이름은 겹치지 않는다. 합칠 때 둘 다 넣으면 된다 |

---
### 4. 변환 때 알아 둘 약점

#### W1. 몸은 가만히 있고 파티클만 도는 스킬 — 71개

- **클립 1개(0.4~0.7초) + 몸 이동 없음 + 파티클**인 스킬이 71개다(2.2).
- 특히 효과 시간과 동작 시간의 차이가 크다.

| 스킬 | 클립 | 효과 지속 | 그동안 몸 |
|---|---|---|---|
| 청룡 강림 `w_cr_3` | `w3d_m_raise` 0.6초 1번 | 211틱(10.5초), 이미터 6,224, 번개 15 | 서 있음 |
| 현무 천수진 `w_hm_4` | `smash` 0.6초 1번 | 215틱 | 서 있음 |
| 흑룡 결계 `w_hr_4` | `smash` 1번 | 173틱 | 서 있음 |
| 현무 사신독굴 `w_hm_2` | `w3d_m_raise` 1번 | 170틱, 56타 | 서 있음 |
| 매의 눈 암흑 강림 `j_hawkeye_2` | `w3d_bow_up` 1번 | 170틱, 96타 | 서 있음 |
| 사냥꾼 영혼의 소용돌이 `j_hunter_3` | `w3d_bow_up` 1번 | 150틱 | 서 있음 |
| 심연화 `jh_abyss_4` | `w3d_m_raise` 1번 | 172틱(버프) | 서 있음 |
| 시간 붕괴 `jh_chrono_4`, 시간 결계 `jm_archmage_3`, 천체 붕괴 `jm_archmage_4`, 만뢰 `jm_stormlord_4` | `raise` 1번 | 72~82틱 | 서 있음 |

- MagicSpells 18개는 원본(자바)에 플레이어 모션이 없던 것에 `jobs.js`가 범용 클립 하나를 붙인 것이다. 동작 설계 자료는 사실상 **설명 문장과 파티클 색**뿐이다.

#### W2. 동작이 판정·연출과 맞지 않는 곳

1. **클립 끊김**: 사신수 콤보가 3~6틱마다 새 `anim()`을 부른다. 0.42~0.6초 클립이 시작 직후 잘린다.
   - 청룡 ① 유수: 12틱에 `dash → slash_down → slash → slash_down → slash`(`cheongryong.js`, 시뮬 1:slash_down 4:slash 7:slash_down 10:slash).
   - 백호 ② 질풍조: 11틱에 4클립.
   - 와선창: 39틱에 6클립.
   - 클립이 blendOut 0.15초로 섞이므로 팔이 떨리는 모양이 된다.
2. **도약·비행을 넉백으로 처리**: 위치가 서버 넉백(`applyKnockback`)과 텔레포트로 움직인다. 클립과 이동이 따로 논다.
   - 홍련군무 `w_jj_4`: 112틱 동안 KB×100 + TP×33.
   - 천룡추: KB×45 + TP×4.
   - 흑룡 비행 `w_hr_2`: 클립 없이 TP×108(매 틱). 몸은 기본 서기 자세로 용 위에 붙어 있다.
3. **투사체 판정이 발 위치 기준이다**(`ms.js:318-376` `proj`).
   - 탄은 머리 높이 −0.2(약 y+1.42)에서 나간다.
   - 맞음 판정은 `around(pos, hitR 1.1~1.3)`인데, 이것이 대상의 `location`(발)까지의 3D 거리를 잰다.
   - 평지에서 수평으로 쏘면 거리가 1.42를 넘어 **화살이 몸을 통과하는데 판정이 없다**. 시뮬에서 `j_archer_1` 관통 사격과 `j_archer_3` 후방 도약 사격이 0타였다.
   - 실제 게임에서는 몸을 조준해 아래로 쏘면 맞는다. 하지만 시각적으로 화살이 몸을 지나가는데 안 맞는 경우가 생긴다. `fan_volley` 등 `M.proj`를 쓰는 spellbook 스킬이 모두 같다.
4. **바닐라 번개 엔티티**: `minecraft:lightning_bolt`를 실제로 소환한다(`cheongryong.js:109, 630, 644`, `mage.js:414`).
   - 번개는 자체 피해와 불을 주고, `world_rules`(PvP·파티) 규칙을 거치지 않는다.
   - 청룡 강림 1번에 15개다.
5. **연계 마무리의 일부가 비어 있다**: msdata에 없는 스펠 이름이 있어 조용히 건너뛴다(`msrun.js:151` `if (!sp) return false`).
   - `네일링SRCmulti → 네일링SlCstun`
   - `쉐도어RCmultiM → 쉐도어RCMulti2 → 쉐도어RCpain2`(두 번째 타가 없다. 시뮬 4타/1몹)
   - `쉐도어SRCmulti → pain2`
6. **동작 방향과 이동 방향이 반대**: 설원 궁수 혹한의 연격 `j_sniper_1`은 `shoot` 클립 중에 뒤로 넉백(0,−1,0.6,0.6)했다가 앞으로 돌진(2,−0.3)한다. 클립 하나가 두 이동을 덮는다.

#### W3. 시전당 파티클이 많은 스킬 (iPad 렉 후보)

| 스킬 | 이미터 총수 | 초당 최대 | n 합(입자) | 예산 적용 |
|---|---|---|---|---|
| 주작 홍련군무 `w_jj_4` | 12,052 | **3,090**(틱당 약 155) | 361,449 | 없음(`jujak.js:36`) |
| 현무 천수진 `w_hm_4` | 11,599 | 2,231 | 231,757 | 없음(`hyeonmu.js:48`) |
| 흑룡 천쇄 `w_hr_3` | 8,986 | 754 | 298,041 | 있음 |
| 청룡 강림 `w_cr_3` | 6,224 | 912 | 230,786 | 없음 |
| 흑룡 결계 `w_hr_4` | 6,199 | 769 | 236,030 | 있음 |
| 흑룡 비행 `w_hr_2` | 4,053 | 764 | 130,088 | 있음 |
| 청룡 천룡추 `w_cr_4` | 3,272 | 931 | **470,723** | 없음 |
| 주작 비상 `w_jj_3` | 3,154 | 1,002 | 165,606 | 없음 |
| 현무 사신독굴 `w_hm_2` | 1,908 | 478 | 34,638 | 없음 |
| 총칼 사격 `j_paladin_1` | 1,521 | 451 | (mss, n 미집계) | msrun 틱당 36 |
| 주작 연사 `w_jj_2` | 1,434 | 567 | 77,618 | 없음 |
| 백호 천붕 `w_bh_4` | 612 | 233 | 177,853 | 없음 |
| 청룡 와선창 `w_cr_2` | 292 | 234 | 113,514 | 없음 |

- 사신수 4파일과 spellbook/elements는 `pbudget.spend`를 거치지 않는다. 그 파일들의 `pt()`는 그대로 `spawnParticle`한다.
- 예산이 있어도 서버 추정치일 뿐이다. 4명이 동시에 쓰면 4배가 된다.
- **상시 부하**
  - 현무의 방패를 누르고 있는 동안 2틱마다 `shieldArt(n 520)`를 그린다(`hyeonmu.js:145-150`). 막는 동안 초당 약 5,200입자다.
  - 3D 무기 모델은 플레이어 몸 geometry로 항상 그려진다. 큐브 1,300~1,900개(흑룡의 검 1,894)다.
- 소리 반복: 무녀 오방 표식 `j_priest_3` 1번 시전에 `mob.wither.shoot`×31·`mob.blaze.hit`×30·`mob.bat.takeoff`×30, 무녀 풍신 결계 `j_priest_2`에 `mob.enderdragon.hit`×24.

#### W4. 중복

- **헬퍼 복사본**: `pt()`가 11개 파일에 있다(warrior·mage·reaper·hidden_jobs·cheongryong·baekho·jujak·hyeonmu·fiends·heukryong·rex_skills의 `fx`). `hitter()`·`later()`·벡터 함수도 파일마다 있다. 같은 이름인데 예산 적용 여부가 다르다(1.3).
- **`W3D_MAP` 두 벌**: `skills.js:191-200`과 `ms.js:177-186`. 내용이 어긋나 흑룡의 검만 3D 근접 대체 클립을 못 받는다.
- **같은 일을 하는 두 경로**: spellbook의 MagicSpells 재현 스펠(`spellbook.js:300-315` "창 돌격"이 `바이던트RCMulti1`을 손으로 옮긴 것)과 msdata 원본 실행.
- **이름 겹침**: `j_hunter_1` "영혼 수확 돌격"과 `jr_soul_reaper_4` "영혼 수확", `jw_destroyer_1` "대지 가르기"와 사신수 설명의 "땅을 가른다". 변환 표에서는 id로 구분해야 한다.
- **같은 클립 공유**: `iai_ready/iai_dash`를 월하 일섬과 천룡추가 같이 쓴다. `gear_*` 17종(4종 미사용)은 혼돈·흑룡 기동 엔진(`fiends.js` ODM)을 같이 쓴다.
- 3D 무기 컨트롤러 24개가 6계열의 복사본이다. 렉스 7개는 기존 컨트롤러를 그대로 빌려 쓴다(`player.entity.json` `rpgw_ctrl_rex_*`).

#### W5. 깨졌거나 쓰이지 않는 것

| 항목 | 근거 |
|---|---|
| 직업 스킬 비용 두 번 조정 | `skills.js:50-53, 76` + `jobs.js:165-172` (1.2) |
| msdata에 없는 스펠 3개 | 4장 W2-5 |
| 클립 미사용 4개: `gear_swing`, `gear_orbit`, `gear_orbit_l`, `gear_torpedo` | 스크립트 어디에도 문자열 없음 |
| 플레이어에게 사실상 안 나오는 클립 3개: `bow_draw`, `reload`, `bow_hold` | 유일한 호출처 `jujak.js:244, 279, 423`이 주작의 활을 든 상태라 `w3d_bow_*`로 바뀜 |
| 3D 무기 클립 미사용 14개: `*.stance_down`, `*.walk_down`(12), `vswing`, `hit_swing` | 3.2 |
| `s.next`, `s.hit` 경로 | `skills.js:242, 260-265, 302-305`. `JOB_SKILLS`에 이 필드를 쓰는 스킬이 하나도 없다(죽은 코드) |
| 혼돈의 낫 ③ 없음 | `w_hd_3`이 흑룡 ③ 천쇄로 옮겨짐(`skills.js:41` 주석, `fiends.js:873-878`). 쉬프트+점프는 아무 일도 하지 않는다 |
| 설명 자리표시 | `j_paladin_2` 악마 사냥: "악마사냥꾼 데런의 기술."(`jobs.js:134`). 실제 효과는 msdata `총칼SRCmulti1`(98틱, 18타/6몹, mss 이미터 218) |
| 되감기 `jh_chrono_3` | 위치 기록(`hidden_jobs.js:110-121 HIST`)이 비어 있으면 아무 일도 하지 않고 비용만 쓴다(`tm_rewind` 196 `if (!pst) return;`이 비용 차감 뒤에 있음) |

#### W6. 변환에 바로 쓸 수 있는 사실

- 원본 동작 어휘는 **범용 클립 10종 + 이아이 2 + 기동 `gear_*` 13(17 중 사용) + 3D 대체 7**이 전부다. 스킬별 고유 몸 동작이 거의 없으므로(4개), Bladework 동작을 새로 만드는 것이 "원본 동작을 잃는" 일은 아니다. 원본의 정체성은 **파티클 색·모양, 카메라 연출, 이동 패턴(넉백·텔레포트)**에 있다.
- 원본 이동 패턴 중 Bladework 이동 상한(`arcania_overhaul.md` 6.0.4: 순간이동 1회, 5블록 이하)을 넘는 것
  - 망령 행진: TP×3
  - 총칼 사격: TP×16(그림자 이동 연타)
  - 홍련군무: TP×33
  - 흑룡 비행: TP×108
  - 백호 습격: 주변 적마다 등 뒤로 TP×6
  - 주작 화시 3단 조준: 플레이어를 약 30블록 위로 옮기고 `rpg:jj_decoy`를 남김(시뮬 TP 0.5, 94, 0.5)
- 원본 파티클 계열 접두사는 무기·직업 테마별이다(`rp/particles`, 830개): `wr_`(강철), `mn_`(달), `bl_`(피), `dr_`(용염), `mc_`(마법진), `ar_/el_/as_/lt_`(비전/원소/성좌/번개), `sr_/tm_/ab_/sp_`(히든), `cr_/bh_/jj_/hm_`(사신수), `hd_/qq_/tw_/tt_`(사흉), `hr_/hrd_`(흑룡), `rx_`(렉스), `vfx_`(elements), `ms_*`(spellbook), `mss_*`(MagicSpells 610개). 색·모양 참고 자료로는 앞의 21계열이 정리돼 있다. `mss_*`는 해시 이름이라 찾기 어렵다.


---

## B. 시각 효과 시스템 분석 — 파티클 · 효과 엔티티 (Arcania/Line Age + Bladework 동시 탑재, iPad 기준)

분석 대상
- Arcania BP: `(원본 압축 해제)/arc/bp` (스크립트 `bp/scripts`, Script API 1.19), RP: `(원본 압축 해제)/arc/rp`
- Bladework: `/home/user/Ya/bladework/BP`, `/home/user/Ya/bladework/RP`
- 방법: 모든 파티클 JSON을 파싱(`(임시 작업 폴더 — 보존 안 됨)/tools/parts.py`, `stats.py`), msdata.js의 스펠 데이터를 실행 규칙대로 모의 실행(`(임시 작업 폴더 — 보존 안 됨)/tools/sim.py`). 수치는 JSON 그대로, 변수(`variable.n`, `variable.life`)는 스크립트에서 넘기는 값으로 풀었다.
- "피크 동시 입자 수" = steady: `min(max_particles, spawn_rate × min(active_time, 입자 수명))`, instant: `num_particles`(스크립트가 넘긴 n).

---

### 0. 핵심 결론 (먼저 읽을 것)

1. **진짜 무거운 것은 `mss_*` (MagicSpells 이식) 610개다.** 한 이미터가 최대 700입자를 0.05~0.75초 안에 뿌리고, 무기 스킬 한 번에 이미터가 수십~수백 개 나온다. 모의 실행 결과 쉐도어 우클릭(`쉐도어RCmultiM`) 1회가 **약 29만 입자 생성, 동시 약 20만**, 크티아스 SL(`크타아트SLCmulti2`)이 **생성 59만 / 동시 약 23만**이다. iPad에서는 확실히 프레임이 떨어진다.
2. **Arcania의 자동 감량 장치(world_rules.js의 단계 1~6)는 mss를 거의 못 센다.** 입자 수를 `variable.n`으로만 세는데 mss 이미터는 `variable.n`을 쓰지 않아서 **700입자짜리 이미터도 1개로 계산된다**(world_rules.js:164-170). 상한이 60000인데 실제 부하는 수백 배까지 커도 단계가 오르지 않는다.
3. **영구 이미터 누수**: `총칼SRCPP3`이 수명 `1e11`초짜리 이미터 3종(`rpg:mss_610b3793c3`, `mss_8df24fbde0`, `mss_ec58ab8225`, spawn_rate 0)을 투사체가 지나가는 매 틱 만든다. **한 번 쓸 때마다 약 62개의 보이지 않는 이미터가 청크가 내려갈 때까지 남는다**. 각 이미터는 매 프레임 Molang `per_update_expression`을 계산한다.
4. 효과 엔티티 `rpg:fx`(보스 예고판·폭발판·3D 모형)는 동시 100개 상한, 장식은 틱당 5개로 제한되어 비교적 잘 관리된다. 다만 **땅에 까는 반투명 판의 지름이 20~26블록**(FX4.shock 22, dust 24, crack 20~26)이고 여러 장이 겹쳐 **오버드로가 크다**. 플립북 텍스처 84장(192×1536)은 다 읽어 들이면 **약 95MB(RGBA 기준)** 이다.
5. **사용되지 않는 Arcania 파티클은 16개**뿐이다(`fx_*` 11개, `cr_bslash`, `hd_gas`, `hd_ghost`, `hd_line`, `hr_dragon`). mss 610개는 msdata.js에서 모두 참조된다. 다만 msdata의 무기 12종(ROOTS)을 쓰지 않는다면 610개가 통째로 쓸모없다.
6. Bladework와는 **id 충돌이 없다**(`bw:` / `rpg:` / `mm:`). 다만 **같은 타격에 두 팩이 동시에 효과를 낸다.** 치명타일 때 `minecraft:critical_hit_emitter`가 Arcania combat.js:155, Bladework attack.js:148에서 한 번씩, 거기에 Arcania 피해 숫자 엔티티와 Bladework 별빛·잔상이 더해진다. 또 **두 RP가 모두 `minecraft:player` 클라이언트 엔티티(player.entity.json)를 덮어쓴다**. 이것은 우선순위가 낮은 쪽 플레이어 애니메이션·효과가 통째로 죽는 충돌이다.

---

### 1. Arcania 파티클 인벤토리 (rp/particles, 830개)

모든 파일이 `emitter_lifetime_once`이다(looping 없음). 재질은 alpha 642 / blend 140 / add 48, 충돌(`particle_motion_collision`)은 14개, 플립북은 5개, curves는 0개.

#### 1-1. 패밀리별 표

| 패밀리 (id 접두) | 용도 (사용 스크립트) | 파일 수 | instant/steady | 재질 alpha/blend/add | 스크립트가 넘기는 최대 n (또는 피크) | 입자 수명 | 충돌 | 플립북 | 텍스처 |
|---|---|---|---|---|---|---|---|---|---|
| `rpg:mss_*` | 자바 MagicSpells 무기 12종 스킬 (msdata.js → msrun.js) | 610 | 1/609 | 544/44/22 | 피크 최대 700, 중앙값 120 | `variable.life×(0.85~1.15)`, life 0.6이 8349/8684회 | 0 | 0 | particles (바닐라 아틀라스) |
| `rpg:cr_*` | 청룡 (cheongryong.js, 흑룡 몸통 `hrd` 공용) | 28 | 18/10 | 21/7/0 | **3800** (`cr_bighead`, cheongryong.js:952) | life×(0.8~1.2), 0.35~2.2s | 3 | 0 | particles, rpg_cr_dragonhead/orb/snow/spear |
| `rpg:hm_*` | 현무 (hyeonmu.js) | 17 | 17/0 | 5/12/0 | 800 (`hm_dome`, hyeonmu.js:833) | ≤0.9s | 3 | 0 | rpg_hm, rpg_hm_shield |
| `rpg:hd_*` | 혼돈/낫 (fiends.js) | 16 | 16/0 | 16/0/0 | 150 | ≤0.8s | 0 | 0 | particles, rpg_hd_scythe_smoke |
| `rpg:rx_*` | 렉스 스킬 (rex_skills.js) | 15 | 15/0 | 0/12/3 | 200 | life×0.75~ | 2 | 0 | rpg_rx |
| `rpg:hr_*` | 흑룡 (heukryong.js) | 13 | 13/0 | 13/0/0 | 900 (`hr_dome`, 2틱마다, heukryong.js:406) | ≤0.85s | 0 | 0 | particles |
| `rpg:bh_*` | 백호 (baekho.js) | 13 | 11/2 | 12/1/0 | **2400** (`bh_art_fall`, baekho.js:496) | ≤0.85s | 1 | 3 | rpg_bh_art(_solid), rpg_bh_boom |
| `rpg:fx_*` | 일반 스킬 (skills.js `fx()`, dash.js) | 13 | 6/7 | 1/1/11 | steady 고정, 최대 810 (`fx_sigil`) | 0.45~1.1s | 1 | 0 | particles |
| `rpg:vfx_*` | 원소 반응 (elements.js), `vfx_flash` 청룡 | 9 | 2/7 | 0/0/9 | 900 (`vfx_ring` max), 60 | 0.25~1.4s | 0 | 0 | rpg_glow, rpg_spark |
| `rpg:jj_*` | 주작 (jujak.js) | 9 | 9/0 | 8/1/0 | 1400 (`jj_bow`, 4틱마다, jujak.js:567) | 0.3s | 0 | 2 | rpg_jj_bow/bigarrow, rpg_bh_boom |
| `rpg:el_*` | 원소술사 (mage.js) | 6 | 6/0 | 0/6/0 | 180 | ≤0.8s | 0 | 0 | rpg_el |
| `rpg:ab_*` `sp_*` `tm_*` | 히든 직업 심연/정령/시간 (hidden_jobs.js) | 5+4+5 | 전부 instant | blend 위주 | 260 / 60 / 120 | ≤0.7s | tm 1 | 0 | rpg_ab, rpg_sp(_beasts), rpg_tm |
| `rpg:mn_*` `dr_*` `bl_*` `wr_*` | 전사 계열 (warrior.js) | 5+5+4+4 | 전부 instant | 혼합 | 420 / 160 / 260 / 150 | ≤0.92s | dr 1, bl 1 | 0 | rpg_mn/dr/bl/wr |
| `rpg:ar_*` `as_*` `lt_*` | 마법사 계열 (mage.js) | 3+4+4 | 전부 instant | blend | 90 / 320 / 140 | ≤0.8s | 0 | 0 | rpg_ar/as/lt |
| `rpg:qq_*` `tt_*` `tw_*` | 사흉 궁기·도철·도올 (fiends.js) | 4+4+4 | 전부 instant | blend 위주 | 90 / 220 / 140 | ≤0.85s | tw 1 | 0 | rpg_qq/tt/tw |
| `rpg:sr_*` | 사신 (reaper.js) | 5 | 5/0 | 0/5/0 | 40 | ≤0.7s | 0 | 0 | rpg_sr |
| `rpg:mc_*` | 마법진 (magic.js drawMagic) | 5 | 5/0 | 0/5/0 | 변수 | variable.life | 0 | 0 | rpg_mc |
| `rpg:hrd_*` | 흑룡 몸통 (cheongryong.js `PX="hrd"`) | 5 | 5/0 | 4/1/0 | 300 (head/headfill) | ≤0.88s | 0 | 0 | particles |
| `rpg:ms_*` | EffectLib 곡선/구/나선/별 (ms.js eq/ball/helix/star) | 4 | 0/4 | 4/0/0 | `variable.n` ≤600 (ms.js:75) | life×0.8~ | 0 | 0 | particles |
| `rpg:nav_*`, `rpg:waystone_*` | 길 안내, 웨이스톤 | 3+3 | instant | alpha / add | 8 / 4 | 1.1~1.6s | 0 | 0 | rpg_nav, rpg_waystone_* |
| `mm:beam` (beam.json) | 미니맵 핀 빔 (minimap/pins.js:432) | 1 | instant | blend | 1 | 3s | 0 | 0 | mm_beam |

참고: 파일 이름(`rpg_cr_arc.json`)과 식별자(`rpg:cr_arc`)가 다르다. `rpg_` 접두는 파일에만 붙는다.

#### 1-2. mss 610개 세부 분포

- steady 609개, 그중 **302개가 active 0.05초**(실질적으로 순간 방출). 나머지 active는 0.75(49), 0.2(45), 0.15(41), 0.1(37), 0.5(36), 5.0(18), 3.0(13), 8.5(6), 10.0(4), **1e11(3)**.
- spawn_rate 상위 값: 20(154), 933.33(45), 1000(44), 600(40), 1400(29), 2000(28), 14000(12). max_particles: 1(152), **700(128)**, 50(48), 90(39), 200(34), 540(18).
- 피크 분포: 0~99 → 288개, 100~199 → 57, 200~299 → 58, 300~499 → 33, 500~699 → 46, **700 → 128개**.
- 크기: `variable.size × 0.2`가 543개(0.16~0.24블록 점), ×0.4가 33, ×0.26이 17, **×0.8이 11**(blend 재질, 0.8블록 반투명 점). `variable.size`는 msrun.js:56에서 `ctx.size ?? 1`.
- 모든 mss는 `facing_camera_mode: lookat_xyz`, `per_update_expression`(variable.prog)을 매 프레임 계산하고, 위치 식에 `math.cos/sin`이 6~10번 들어간다(이미터 shape offset이 입자마다 평가됨). CPU 측 Molang 비용도 크다.
- **이미터 하나에 입자 하나 패턴**: max_particles 1짜리 152개와 `mss_burst` n=1(2238회 참조)이 있다. 이미터 생성 오버헤드가 입자 하나 그리는 비용보다 크다.
- 참조 횟수: msdata.js에 효과 11306건이 있다. 파티클 8684건(609개 id 전부 사용), burst 2479건, 소리 143건.

#### 1-3. 단일 파티클 상위 30 (피크 동시 입자 × 수명 × msdata 참조 수 순)

| # | id | 재질 | rate | max | active(s) | 수명(s, life×1.15) | 피크 | 피크×수명 | 참조 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | rpg:mss_b9298da19d | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 7 |
| 2 | rpg:mss_52518897ed | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 5 |
| 3 | rpg:mss_d7163e39c8 | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 5 |
| 4 | rpg:mss_2d064cde3e | add | 28.24 | 240 | 8.5 | 9.77 | 240 | 2346 | 6 |
| 5 | rpg:mss_f5eeeb4a54 | blend(×0.4) | 28.24 | 240 | 8.5 | 9.77 | 240 | 2346 | 6 |
| 6 | rpg:mss_170de669bd | alpha | 70 | 700 | 10.0 | 11.96 | 700 | 8372 | 1 |
| 7 | rpg:mss_8cc805d47d | alpha | 70 | 700 | 10.0 | 11.96 | 700 | 8372 | 1 |
| 8 | rpg:mss_8f0d7c0a48 | alpha | 70 | 700 | 10.0 | 11.96 | 700 | 8372 | 1 |
| 9 | rpg:mss_b2671b7fd1 | alpha | 700 | 700 | 1.0 | 1.61 | 700 | 1127 | 4 |
| 10 | rpg:mss_efd9480965 | add | 141.41 | 700 | 4.95 | 6.15 | 700 | 4307 | 1 |
| 11 | rpg:mss_3648d0df66 | add | 14000 | 700 | 0.05 | 0.92 | 700 | 644 | 5 |
| 12 | rpg:mss_1bad035bf1 | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 1 |
| 13 | rpg:mss_26506ef6d4 | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 1 |
| 14 | rpg:mss_4d95562dcf | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 1 |
| 15 | rpg:mss_4da182a909 | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 1 |
| 16 | rpg:mss_c6d31d0ad5 | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 1 |
| 17 | rpg:mss_e7d1f1faa9 | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 1 |
| 18 | rpg:mss_eff8a9a1dc | alpha | 108 | 540 | 5.0 | 5.75 | 540 | 3105 | 1 |
| 19 | rpg:mss_7a0456e449 | alpha | 933.33 | 700 | 0.75 | 1.32 | 700 | 926 | 3 |
| 20 | rpg:mss_400d0f50d6 | alpha | 92 | 460 | 5.0 | 5.75 | 460 | 2645 | 1 |
| 21 | rpg:mss_3be8a9ddef | alpha | 88 | 440 | 5.0 | 5.75 | 440 | 2530 | 1 |
| 22 | rpg:mss_585724799e | alpha | 84 | 420 | 5.0 | 5.75 | 420 | 2415 | 1 |
| 23 | rpg:mss_3e8acc1a1d | add | 28.24 | 240 | 8.5 | 9.77 | 240 | 2346 | 1 |
| 24 | rpg:mss_60e0482d2c | add | 28.24 | 240 | 8.5 | 9.77 | 240 | 2346 | 1 |
| 25 | rpg:mss_71203a27dc | blend | 28.24 | 240 | 8.5 | 9.77 | 240 | 2346 | 1 |
| 26 | rpg:mss_8e2ed7045c | blend | 28.24 | 240 | 8.5 | 9.77 | 240 | 2346 | 1 |
| 27 | rpg:mss_6e9064e1e6 | alpha | 2000 | 100 | 0.05 | 11.5 | 100 | 1150 | 2 |
| 28 | rpg:mss_c02fbc39d4 | alpha | 80 | 400 | 5.0 | 5.75 | 400 | 2300 | 1 |
| 29 | rpg:mss_163a743bdf | alpha | 2333.33 | 700 | 0.3 | 0.8 | 700 | 564 | 4 |
| 30 | rpg:mss_1eba10c593 | alpha | 180 | 540 | 3.0 | 3.45 | 540 | 1863 | 1 |

mss가 아닌 것 중 고정 수치로 가장 무거운 것: `rpg:fx_sigil` / `fx_sigil_wall`(steady 1800/s, max 1200, active 0.6 → 피크 810, add). 둘 다 **미사용**이다.

스크립트가 n을 크게 넘기는 instant(1회 기준):

| id | n | 호출 빈도 | 위치 | 비고 |
|---|---|---|---|---|
| rpg:cr_bighead | 3800 | 용 비행 중 매 틱 (`draw()`) + 꼬리 `cr_bigbody` 24마디 × (≈20~115) | cheongryong.js:948-952 | life 0.2 → 동시 약 1.5~2.4만 |
| rpg:bh_art_fall | 2400 | 도끼 낙하 동안 반복 | baekho.js:496 | 텍스처 rpg_bh_art_solid |
| rpg:jj_bow | 1400 | 4틱마다 | jujak.js:567 | life 0.3 → 동시 약 1400~2800 |
| rpg:hr_dome | 900 → 700 | 2틱마다(0~14틱) → 4틱마다 8초 | heukryong.js:406-407 | 그 위에 `hr_sigil` 520 / 6틱 |
| rpg:hm_dome | 800 | 1회 (+380×6, 330 반복) | hyeonmu.js:793-833 | blend |
| rpg:cr_wave (wave) | 700 / 450 / 150×8 | 궁극기 | cheongryong.js:613-615 | |

---

### 2. 스크립트 참조 여부 (사용/미사용)

방법: `bp/scripts` 전체(msdata.js 제외)에서 따옴표로 둘러싼 짧은 이름(`"cr_slash"`)과 전체 id를 찾고, 템플릿을 풀었다.
- `` `rpg:${name}` `` 헬퍼가 있는 곳: hidden_jobs.js:44, baekho.js:39, jujak.js:41, heukryong.js:51, elements.js:28, rex_skills.js:61, hyeonmu.js:53, skills.js:186, magic.js:19, warrior.js:43, mage.js:43, cheongryong.js:31, fiends.js:45, reaper.js:45
- `` `${PX}_line|_glow|_body|_headfill|_head` ``: PX = "cr" 또는 "hrd"(cheongryong.js:336, heukryong.js:140 `px: "hrd"`)
- mss: msrun.js:57 `dim.spawnParticle(f.p, …)`. f.p는 msdata.js 데이터이고 609개 id 전부 등장한다. `rpg:mss_burst`는 msrun.js:47에서 쓴다.
- `rpg:ms_curve/ball/helix/star`: ms.js:97-127 (ms.js를 import하는 모듈 16개)

**미사용 16개**

| 패밀리 | 미사용 / 전체 | id |
|---|---|---|
| rpg_fx | 11 / 13 | fx_beam, fx_bolt, fx_pillar, fx_rise, fx_shard, fx_sigil, fx_sigil_wall, fx_slash, fx_spark, fx_sphere, fx_spiral (사용: fx_ring, fx_puff — dash.js:47-48) |
| rpg_cr | 1 / 28 | cr_bslash |
| rpg_hd | 3 / 16 | hd_gas, hd_ghost, hd_line |
| rpg_hr | 1 / 13 | hr_dragon |

조건부로 사용되지 않는 덩어리: mss 610개는 MagicSpells 무기 12종(ROOTS: 클라우, 블라디, 바이던트, 네일링, 쉐도어, 크티아스, 도살자, 도사, 데런, 발뭉, 응룡, 섀도우)에서만 쓰인다. Bladework와 같이 쓰면서 이 무기들을 빼면 610개 파일(약 1.6MB JSON)이 통째로 빠진다.

바닐라 파티클 사용: `minecraft:critical_hit_emitter`(combat.js:155·289, world_rules.js:77, artifact.js:332, rex.js:430, ore.js:45, qengine.js), `huge_explosion_emitter`(jujak.js:354·844·879·986, mage.js:206·292, hyeonmu.js:831, cheongryong.js:602, baekho.js:80), `large_explosion`, `totem_particle`, `villager_happy` 등.

---

### 3. MagicSpells(ms/mss) 효과 파이프라인

```
스킬 입력(skills.js → MSR.cast) ─▶ msrun.js cast(ctx, name, target, at, depth≤40)
   ├ play(ctx, sp, "caster"/"target"/"special", loc)  : sp.fx[] 중 pos가 맞는 것, delay 틱 뒤
   │    └ playOne: spend(p) 예산 (BUDGET=36 이미터/플레이어/틱, msrun.js:29-35)
   │        ├ f.burst → rpg:mss_burst (variable.n = min(60, n), variable.r)
   │        └ f.p     → MolangVariableMap{color, yaw, ori, life=f.l, size} → dim.spawnParticle(f.p)
   ├ MultiSpell: spells[]를 "DELAY n" 간격으로 재귀 cast
   ├ ParticleProjectileSpell: system.runInterval(iv) 매 스텝 위치 이동
   │    └ n % special-effect-interval == 0 이면 "special" fx 전부 재생, hit-air-during이면 하위 스펠도 매 스텝 cast
   └ AreaEffectSpell: 범위 대상마다 하위 스펠 cast (대상 수만큼 배수)
클라이언트: steady 이미터가 active_time 동안 rate로 방출 → 입자 수명(variable.life×0.85~1.15) 후 소멸 → 이미터 종료
```

예산: 플레이어당 **틱당 36 이미터**(소리는 제외). 넘친 것은 **버린다**(뒤로 미루지 않음). 이미터당 입자 수에는 제한이 없어서, 이 예산은 "36 × 700 = 틱당 25200 입자"까지 허용한다.

#### 3-1. 무기 스킬 1회 비용 (모의 실행)

가정: 투사체는 대상에 맞지 않고 끝까지 날아감, 범위 스펠의 대상은 1명, 예산 36/틱 적용, 입자 수명 = life × 1.15.

| 무기 | 스킬 루트 | 이미터 수 | 생성 입자(예산 전) | 최대 이미터/틱 | **동시 입자 피크(예산 후)** | 길이(틱) |
|---|---|---|---|---|---|---|
| 쉐도어 | 쉐도어RCmultiM (우클릭, 쿨 8) | 428 | 265,370 | 40 | **204,970** | 21 |
| 크티아스 | 크타아트SLCmulti2 | 1,728 | 595,200 | 120 | **228,720** | 76 |
| 데런 | 총칼SRCmulti1 | 693 | 280,806 | 21 | **138,600** | 118 (+영구 이미터 62) |
| 네일링 | 네일링SLCmulti2 | 70 | 40,040 | 10 | 34,440 | 36 |
| 크티아스 | 크타아트SRCPP1 | 35 | 24,500 | 9 | 24,500 | 26 |
| 데런 | 총칼RCMulti2 | 1,145 | 54,055 | 56 | 21,840 | 99 |
| 네일링 | 네일링SRCmulti | 35 | 19,460 | 27 | 19,460 | 20 |
| 도살자 | 도살자SLCMultiM | 208 | 54,980 | 17 | 17,240 | 66 |
| 데런 | 총칼SLCMultiM | 77 | 21,860 | 6 | 17,270 | 21 |
| 바이던트 | 바이던트SRCPP1 | 29 | 16,800 | 13 | 16,800 | 25 |
| 발뭉 | Balmung_ShiftL | 289 | 16,050 | 14 | 15,650 | 209 |
| 바이던트 | 바이던트SLCmulti1 | 88 | 61,600 | 10 | 12,600 | 151 |
| 크티아스 | 크타아트RCPPc | 182 | 17,600 | 38 | 12,960 | 21 |
| 클라우 | 클라우SLCMulti1 | 106 | 12,410 | 22 | 12,410 | 11 |
| 쉐도어 | 쉐도어SLCmulti / SRCmulti | 15 / 58 | 10,500 / 13,590 | 10 / 19 | 10,500 / 10,090 | 6 / 153 |
| 바이던트 | 바이던트RCMulti1 | 24 | 14,880 | 8 | 9,920 | 21 |
| 블라디 | RC / SRC / SLC | 16 / 24 / 20 | 5,200 / 16,800 / 9,800 | 16 / 5 / 8 | 5,200 / 5,600 / 5,040 | 1 / 84 / 31 |
| 섀도우 | Shadow_ShiftL_M | 11,339 | 29,605 | 226 | 4,200 | 303 |
| 네일링 | 네일링RCmulti | 6 | 4,200 | 2 | 4,200 | 17 |
| 응룡 | Dragon_ShiftR_M | 9,627 | 13,550 | 122 | 3,232 | 261 |
| 발뭉 | Balmung_ShiftR_M | **85,736** | 96,644 | **1,056** | 2,686 | 335 |
| 도사 | _R_M / _SR_M / _SL_M | 1 / 8 / 101 | 200 / 1,910 / 7,150 | 1 / 2 / 15 | 200 / 1,910 / 2,600 | 1 / 31 / 66 |
| 그 외 | 클라우 RC/SRC, 도살자 RC/SRC, 응룡 R/SL, 섀도우 Q | ≤24 | ≤4,800 | ≤22 | ≤4,800 | 1~2 |

해석
- 쉐도어 우클릭: 투사체 5발(쉐도어RCPP1~5, 거리 0) → 하위 스펠이 21틱 동안 **틱당 20 이미터**를 낸다. 주범은 `mss_86148bc85d`(add, 4666/s, max 700, 0.15s), `mss_14c487720d`(blend, 동일), `mss_d49fd7f3ce`/`mss_71be0787aa`(11000/s, max 550)로 각 105회. 1초 안에 add·blend 반투명 입자가 수만 개 겹친다.
- 크티아스 SL: `mss_b7a83d7df6`/`c732f4d182`/`779877f65f`(140입자 ×192회)와 `mss_c6b687759c`/`6f473f93d9`/`580195edfc`(700입자 ×64회). 틱당 24~48 이미터라 예산 36에 걸려 일부가 **버려진다**(효과가 뜯긴 모양으로 보임).
- 발뭉 ShiftR, 섀도우 ShiftL, 응룡 ShiftR: `mss_burst` n=1을 틱당 수백~1000개 부른다. 입자는 적지만 **스크립트 호출·MolangVariableMap 생성·네트워크 패킷**이 폭증한다(틱당 1056회 시도 → 36개만 통과, 나머지는 `spend()`에서 버려짐).
- 오래 남는 것: `쉐도어SRCPP1`이 8.5초 이미터 16개(`mss_2d064cde3e`·`f5eeeb4a54` 등, 240입자씩)를 내서 **약 3840입자가 10초간 유지**된다. `Shadow_ShiftL_Dagger_PP_TM`은 10.4초 700입자 이미터 2개, `Balmung_Other_Self_AnimatedBall_Area`는 10~10.4초 이미터 2개.
- **영구 이미터**: `총칼SRCPP3`(투사체 55블록, 55 b/s, 간격 1틱 → 20스텝)이 caster 2개 + 매 스텝 special 3개 = 약 62개, active_time 1e11, rate 0. 화면에는 아무것도 안 보이지만 이미터 객체와 매 프레임 `variable.prog` 계산이 남는다.

---

### 4. 효과 엔티티 `rpg:fx` (보스 예고판 · 연출판 · 3D 모형)

#### 4-1. 구성
- BP `bp/entities/rpg_fx.json`: 정수 속성 8개(`rpg:shape` 0~43, `rpg:tex` 0~243, `rpg:size`·`rpg:len` 0~640(×10), `rpg:dur` 1~400, `rpg:mode` 0~9, `rpg:pitch`, `rpg:spin`), 모두 client_sync. 물리·충돌 없음, 피해 무시, `minecraft:timer` 20초 후 `rpg:despawn`(안전장치), family `inanimate/rpg_fx/rpg_helper`.
- RP `rp/entity/rpg_fx.entity.json`: material `entity_alphablend`, 플립북용 `rpg_fx_anim`(`USE_UV_ANIM` 정의, rp/materials/entity.material). 텍스처 244개(t0~t243), 지오메트리 44개.
- pre_animation Molang: 진행도 `v.t = life_time×20/dur`, 크기 `v.s/v.l`, 모드별 envelope, 플립북 프레임 `v.frame = floor(v.t×8)` → `v.uvo = frame/8`(8프레임 세로 스트립).
- 애니메이션 `animation.rpg.fx.main`(rp/animations/rpg_fx.animation.json, 814바이트): root 위치(mode 6 날아감, mode 7 낙하), fx 뼈 회전(pitch, spin×life_time, mode 4 회전 90°/s), 스케일(mode 1 차오름, 2 퍼짐, 3 솟음, 5 직선 차오름, 8·9 envelope).
- 렌더 컨트롤러 `controller.render.rpg_fx`: `Array.geo[q.property('rpg:shape')]`, `Array.tex[q.property('rpg:tex')]`, `Array.mat[v.isflip]`, `uv_anim{offset:[0,v.uvo], scale:[1,v.uvs]}`, `ignore_lighting`.
- 지오메트리 `rp/models/entity/rpg_fx.geo.json`(440KB): 평판(disc/line/cone/slash/ring_v/ground_fb)은 큐브 1개(16×0×16 = 1블록, 스케일로 확대), 3D 모형은 큐브 3~50개(vortex3d 50, vine3d 27, claw3d·dome 24, dragonhead 22). `visible_bounds` 96×96.
- 텍스처 `rp/textures/fx`: 244장, 디스크 13MB. 128² 132장, **192×1536(8프레임 플립북) 84장**, 64² 20장, 256² 8장. RGBA로 풀면 192×1536 한 장이 1.18MB, 84장이 **약 95MB**, 전부 합쳐 약 106MB(밉맵 제외). 가장 큰 PNG는 `fb_burst_*`(306~355KB).
- 스크립트 표 `bp/scripts/fx_table.js`: `FX_SHAPES`(44), `FX_TEX`(244: 예고 `circle_/fill_/line_/linefill_/cone_/conefill_/donut_` × 색, `wave_`, `magic_`, `sigil_`, `fb_*` 플립북, `mat_*`, `shot_*`, `cluster_*` 등).

#### 4-2. 스크립트 측 (bp/scripts/bosses.js)
- `MAX_FX = 100`(bosses.js:91, V12.331에서 140→100), `fxAlive` 카운터(:92). 예고판(tele: `circle_|fill_|line_|linefill_|cone_|conefill_|donut_`)은 100까지, 장식은 `MAX_FX-35 = 65`까지(:127).
- `FX_PER_TICK = 5`(:122): 장식은 틱당 5개, 넘치면 1틱씩 미루고 최대 4번(`_d`), 그래도 안 되면 버린다. 예고판은 즉시 만든다.
- `fx()`(:124-158): `dim.spawnEntity("rpg:fx")` → setProperty 6~8번 → `setRotation` → 속성 확인 → `later(life ?? dur+2)`에서 `fxAlive--`와 `e.remove()`.
- 폴백 `fxParticles()`(:105-119): 속성 등록이 안 된 환경이면 `FX_BROKEN=true`로 바뀌고 바닐라 파티클로 윤곽을 그린다. 원은 `min(48, 10+5r)`점, 예고판은 8틱마다 다시 그린다. 이 경우 예고 원 하나가 dur 동안 수십~수백 개의 바닐라 파티클 호출이 된다.
- 래퍼 `FX`(:160-191, 27종), `FX4`(:197-207, 9종), 보스 성격별 `STYLE`(:208-236: brute/undead/knight/nature/fox/water/dokkaebi/drought). `SIGIL_TIER`(사신수·사흉·용)는 마법진·burst·nova를 쓴다.
- 예고 함수 `teleCircle/teleDonut/teleLine/teleCone`(:264-296): 테두리판 + 채움판(2개) → 시전 끝에 `FX.wave` + 성격별 hit 효과.

#### 4-3. 파이프라인
```
보스 스킬 run(c) ─▶ teleCircle(...) ─▶ fx() ×2 (spawnEntity rpg:fx, setProperty×6~8, 서버→클라 속성 동기화)
  클라: render controller가 shape→geometry, tex→texture, isflip→material 선택
        pre_animation이 v.t(0→1)를 계산하고 animation이 scale/rotation/position, uv_anim으로 8프레임 진행
  서버: later(dur+2) → fxAlive--, e.remove()   (안전장치: entity timer 20s → instant_despawn)
```

#### 4-4. 보스 스킬 1회 비용 (예: 고블린 왕 "철퇴 내려치기", bosses.js:585)
- teleCircle r=3.4: `circle_red` 지름 6.8 + `fill_red` 6.8 (18틱)
- 판정 시: `FX.wave` 지름 7.8(8틱), STYLE.brute.hit: `FX4.shock` 지름 8.2(12틱), `FX4.dust` 8.8(16틱), `FX4.debris` 4.1(burst 3D 5큐브)
- `FX.spike` ×3 (spike 지오 5큐브)
- 합계 **효과 엔티티 9개**, 땅 위 반투명 판 5장이 같은 중심에 겹친다(면적 합 약 300블록²), 바닐라 파티클 0개, 카메라 흔들림 1회.
- 궁극기 "황금 폭탄비"(:631): teleCircle 18회 × (2 + wave 1 + hit 3~4 + orb 1) ≈ **엔티티 126개 / 92틱**. 동시 상한 100(장식 65)에 걸려 장식 일부가 버려진다.
- 큰 연출(STYLE.brute.big): shock 지름 22, dust 24, debris ×6, crack 20 → **지름 20~24블록 판 3장**이 화면 전체를 덮는다. drought.big: flame ×9 + tornado(지름 14, 높이 16) + crack 26.
- 사신수 등급: 같은 판 위에 `FX.burst`(fb_burst 플립북, 텍스처 1.18MB)와 r≥6이면 `FX.nova`(지름 r×2.2)가 추가된다.

#### 4-5. 피해 숫자 · 체력바 (bp/scripts/dmgfx.js)
- `rpg:dmg_num`: 보이지 않는 지오(`geometry.rpg_none`, alphatest)에 nameTag로 숫자를 띄운다. `MAX_NUMS = 24`(:15), 같은 대상에게 6틱 안에 또 맞으면 숫자를 합친다(:34). 수명 18틱, `applyImpulse(0.075)`로 위로 띄운다(:44). 매 틱 정리 루프가 돌고(:156-170), 40틱마다 전 차원에서 `getEntities({type})`로 남은 것을 청소한다(:206-213).
- 이 애드온 몹(`rpg:`): 클라이언트 체력바(`controller.render.rpg_hpbar`, 지오 5큐브, 251개 엔티티 파일에 붙음). 보이는 조건은 `rpg:hpshow || (distance<12 && health<max)`. 서버는 맞을 때 `rpg:hpshow` 속성만 켜고 8초 뒤 끈다(:79-85).
- 바닐라 몹·플레이어: nameTag 2줄 바를 10틱마다 다시 쓴다(:173-189). 바닐라 몹에는 `rpg:hp_tag` 엔티티를 붙여 **2틱마다 teleport + nameTag 갱신**한다(:216-229). 10틱마다 플레이어 주변 12블록·10마리를 조사한다(:192-198).
- 비용: 숫자 하나 = 엔티티 생성 1 + nameTag 1회(합칠 때 추가 갱신). 다단 히트도 6틱 병합 덕분에 대상당 숫자 1개. 동시에 맞는 대상이 많으면 24개에서 오래된 것부터 지운다. 여기에 Bladework가 같은 타격에 별빛·잔상을 따로 그린다(§6).

#### 4-6. 그 밖의 자동 감량 장치 (bp/scripts/world_rules.js)
- **`Dimension.prototype.spawnParticle`과 `Player.prototype.spawnParticle`을 덮어씀**(:150-200). 파티클 이름으로 중요도 0~3을 정하고(필수 `warn|tele|mark…`, 장식 `glow|spark|ember|sigil…`, 배경 `ambient|mote…`, 그 외 "중요" 1), 단계 1~6에 따라 남길 비율을 정한다(TIER_KEEP :90-97). 같은 틱 호출이 장식·배경 150회, 중요 400회를 넘으면 그 틱은 건너뛴다(BURST :172).
- 자동 단계는 "살아 있는 입자 추정치 / ceiling 60000"을 20/35/50/70/90%에서 끊는다(:100).
- **문제**: 추정치는 `variable.n`(없으면 1)만 더한다(:164-170). mss 이미터(최대 700), `rpg:fx_*` steady(최대 1200), `rpg:vfx_ring`(`variable.r×60`/s, max 900)은 **이미터 1개 = 입자 1개로 계산된다**. 그래서 쉐도어 우클릭(실제 동시 20만)이 추정치로는 수백밖에 안 되고 단계가 올라가지 않는다. mss는 이름 규칙상 "중요"(1)라 단계 6에서도 35%가 남는다.
- 참고: 이 프로토타입 덮어쓰기는 Arcania 스크립트 컨텍스트 안에서만 효과가 있다(Bedrock은 팩마다 스크립트 컨텍스트가 분리됨). 따라서 Bladework의 `spawnParticle`은 감량되지 않는다. 두 팩을 합쳐 상한을 관리하는 장치는 없다.

---

### 5. Bladework 효과 시스템

#### 5-1. 파티클 파일 (RP/particles, 163개, 식별자 접두 `bw:`)

| 그룹 | 파일 수 | 형태 | 재질 | 입자/이미터 | 비고 |
|---|---|---|---|---|---|
| `bw:el_*` 원소 스프라이트·스트로크 | 42 | instant | blend 37 / add 5 | 대부분 1 (ash 8, bubble 7, chip 22, drop 12, snow 16, static 12) | 플립북 31, `el_stroke_*` 16종은 크기 = 호 반지름 |
| `bw:azure_*` 청룡 물보라 조각 | 38 | instant | alpha | 1 | 전부 플립북 |
| `bw:tiger_*` 백호 | 29 | instant | alpha | 1 | 전부 플립북 |
| `bw:vermilion_*` 주작 | 18 | instant | blend 16 / alpha 2 | 1 | 전부 플립북 |
| `bw:jjr_*`, `bw:jj_*` 주작 링/불 | 11 + 3 | instant | 혼합 | 1~2, 또는 `variable.n` | |
| `bw:slash_*` (body/glow/hi/rim/ring) | 5 | instant | blend 1 / add 4 | 1 | 큰 쿼드 |
| `bw:stroke_*` (body/glow/hi) | 3 | instant | blend 1 / add 2 | 1 | 플립북 7프레임, `direction_z` 평면 |
| `bw:ribbon(_hot)` | 2 | steady | blend/add | rate=변수, max 500 | |
| `bw:dust` | 1 | steady | alpha | rate 70~150/s, max 400, active=`variable.time`(0.15~0.3s) | 플립북 |
| `bw:ember` 7, `bw:spark` 18, `bw:flash`, `bw:star`, `bw:streak`, `bw:mark`, `bw:focus`, `bw:trail(_line)`, `bw:px(_hot)` | 11 | instant | 거의 add | 1~18 | |

합계: instant 160 / steady 3, alpha 78 / blend 64 / add 21, 플립북 121, 충돌 0. 텍스처 `RP/textures/particle` 151장 1.4MB. Arcania와 **id 충돌 없음**.

효과 엔티티(RP/entity, 17개): `bw:trail_c1`(휘두른 면 모델, eftrail.js:16, 20틱), `bw:azure_coil/dragon/flood/river`, `bw:water_dragon`, `bw:jujak_ghost/ring/river`, `bw:tiger_claw`, `bw:white_tiger`, 보스·NPC(`bw_blademaster`, `bw_duelist` …), 그리고 **`player.entity.json`(minecraft:player)**.

#### 5-2. 스크립트 헬퍼 (BP/scripts)
- util.js:73 `fx()`, :87 `quad()`(크기·수명·회전·rate·법선·색 → 평면 스트로크 1장), :105 `strokeArc()` = **quad 5장**(glow 1.14r, body 0.9r·1.05r·1.0r, hi 1.0r), :116 `elementStroke()` = 원소별 2~3장, :144 `ribbon()` 2장, :151 `dustLane()` = `bw:dust` steady 이미터 1개, :172 `ring()`, :164 `embers()`(7입자), :176 `glow()`, :187 `mark()`, :194 `sprite()`, :203 `directed()`, :212 `lick()`, :221 `wire()`, :229 `starburst()`, :233 `streak()`, :241 `clash()`(star 2 + streak 2 + flash + spark 2×18).
- eftrail.js:9 `efTrail()`: 모드 2 = `bw:trail_c1` 엔티티 1개(20틱). 모드 1 = 동작 길이 동안 매 틱 `bw:trail_line`을 (샘플 수 × **6줄**)만큼 그린다(:26-33). 샘플이 틱당 2~4개면 **틱당 12~24 이미터**.
- attack.js:340-382 `drawArc()`(휘두르기 1회, 기본 `st.fx = 2`):
  - 무원소: `strokeArc` 5장 + `dustLane` 5개(rate 70, 0.15~0.3s → 각 약 10~21입자) + `embers` 6회(42입자) + (s.s>300이면 `ring` 1장)
  - 원소: `elementStroke` 2~3장 + `elementArc`(청룡: `azureSpray` 약 8+4개, `azureDebris` 수십 개, `azureBreakers`; 주작: `emberDebris`) + 폭풍·청룡은 `crackle`(6~14틱 동안 지지직)
- attack.js:127-154 `hitEffects()`(대상 1명당): `minecraft:critical_hit_emitter` 1 + `starburst` 2 + `streak` 1~2 + `embers`(7)
- attack.js:384-401 찌르기 임팩트: starburst 2 + streak 약 8 + ring + embers 4회. :410-455 찌르기/돌진 라인: streak 3~5, ring 3~6, starburst 1~2, embers 2~6
- elements.js, coil.js, jujak.js, tiger.js: 원소·사신수 스킬. `azure_*`/`vermilion_*`/`tiger_*` 스프라이트를 `` `bw:azure_${kind}${rand}` `` 식으로 고른다(elements.js:712, :783, coil.js:70, tiger.js:23).
- feel.js: 파티클을 직접 내지 않는다. 히트스톱(`freezeTicks`), `camerashake`(:247), 효과음. cinema.js: 카메라(`minecraft:free` 프리셋, 어깨 너머)만 다루고 파티클은 없다.

#### 5-3. 휘두르기 1회 대략 비용 (Bladework)

| 상황 | 이미터 | 입자 | 큰 반투명 쿼드 | 비고 |
|---|---|---|---|---|
| 무원소 평타 1타 + 1명 적중 | 약 17 + 6 = 23 | 약 100~150 | 스트로크 5장(반지름 2.5~3.5블록 평면) + 별 2 + 선 1~2 | 쿼드 하나가 화면의 1/4~1/2을 덮을 수 있음 |
| 같은 타격 3명 적중 | +12 | +약 30 | +별 4, 선 2~4 | 대상마다 `hitEffects` |
| 청룡(azure) 원소 1타 | 약 40~80 | 약 40~80(스프라이트 1개씩) | 스트로크 3장 + 플립북 스프라이트 수십 장(alpha) | `crackle` 6틱 추가 |
| efTrail 모드 1 | 동작 동안 틱당 12~24 | 같음 | 가는 선 | 콤보 중 계속 |

---

### 6. 두 팩의 겹침 · 충돌

| 항목 | Arcania | Bladework | 결과 · 권장 |
|---|---|---|---|
| 치명타 불꽃 | combat.js:155 `critical_hit_emitter`(치명), world_rules.js:77(배율>1) | attack.js:36(치명), attack.js:148(**매 적중**) | 한 타격에 바닐라 크리티컬 이미터가 2~3개. Bladework 무기일 때 Arcania 쪽 combat.js:155를 끄거나, Bladework :148을 치명타일 때만 내도록 |
| 피해 숫자 + 적중 섬광 | dmgfx.js `rpg:dmg_num`(엔티티 + nameTag), 체력바 | attack.js:149-153 starburst 2 + streak + embers | 목적이 다르니(정보/타격감) 둘 다 두되, 다단 히트는 Arcania가 6틱 병합하고 Bladework는 병합하지 않는다. Bladework 다단 히트에서 `hitEffects`를 대상당 4틱에 1회로 제한 권장 |
| 사신수 테마 중복 | 청룡 `rpg:cr_*`(28), 백호 `rpg:bh_*`(13), 주작 `rpg:jj_*`(9), 현무 `rpg:hm_*`(17) | 청룡 `bw:azure_*`(38)+`bw_azure_dragon` 등, 백호 `bw:tiger_*`(29)+`bw_white_tiger`, 주작 `bw:vermilion_*`·`bw:jj*`(32)+`bw_jujak_*` | id는 안 겹치지만 **같은 테마의 무기·보스가 양쪽에 다 있다**(Arcania `rpg:jujak_bow`, `rpg:cheongryong_sword` vs Bladework 무기). 동시에 장착·연출될 일은 적지만 리소스는 두 벌을 싣는다 |
| 원소 시스템 | elements.js(`rpg:vfx_*`, 원소 반응) + mage.js `rpg:el_*` | elements.js(`bw:el_*`) | 파일 이름만 같고 컨텍스트가 분리되어 충돌은 없다. 같은 적에게 두 원소 반응이 겹쳐 보일 수 있음 |
| 이름 규칙 | `rpg:fx`(엔티티) / `rpg:fx_*`(파티클) | `fx()` 헬퍼(util.js:73) | 충돌 없음 |
| **플레이어 엔티티** | rp/entity/player.entity.json | RP/entity/player.entity.json | **둘 다 `minecraft:player` 클라이언트 정의를 덮어쓴다.** 팩 순서에서 위에 있는 쪽만 적용되어, 다른 쪽의 플레이어 애니메이션(Arcania `rpg_player.animation.json` 스킬 동작 / Bladework 공격 동작)과 렌더가 사라진다. 두 파일을 하나로 합쳐야 함 (§B 범위 밖이지만 효과에 직결) |
| 전역 감량 | world_rules.js가 자기 컨텍스트의 spawnParticle만 감량 | 감량 없음 | 합산 상한이 없다. 보스전에서 Arcania가 단계 6이어도 Bladework는 전부 그린다 |
| 카메라 | cutscene/cinema(Arcania), bosses.js `camerashake` | cinema.js `minecraft:free`·`bw:orbit` 프리셋, feel.js 흔들림 | 보스 연출 흔들림 + Bladework 히트 흔들림이 겹침 (효과 범위 밖, 참고) |

---

### 7. iPad 부하 평가와 줄이는 방법

#### 7-1. 프레임을 떨어뜨릴 가능성이 높은 순서

| 순위 | 대상 | 이유 | 수치 |
|---|---|---|---|
| 1 | MagicSpells 무기 스킬 (`mss_*`) | 입자 수 폭증, add/blend 반투명, 매 프레임 Molang 삼각함수 | 쉐도어RC 동시 20만, 크티아스SL 23만, 데런SRC 14만 |
| 2 | 용 연출 `cr_bighead`+`cr_bigbody` | 매 틱 약 6000입자 재생성 | 동시 1.5~2.4만 |
| 3 | 영구 이미터 누수 `총칼SRCPP3` | 사용할 때마다 이미터 62개가 쌓임 | 10회 사용 = 620개 |
| 4 | 보스 대형 판 (`FX4.shock/dust`, `FX.crack`, `FX.tornado`, `FX.nova`) | 지름 20~26블록 알파블렌드 판 3~5장 겹침 = 화면 전체 오버드로 3~5배 | brute.big: 22·24·20 |
| 5 | 플립북 텍스처 메모리 `textures/fx/fb_*` 84장 | 192×1536 RGBA 1.18MB × 84 ≈ 95MB | iPad 메모리 압박, 첫 사용 시 끊김 |
| 6 | 흑룡 결계 `hr_dome`+`hr_sigil` (8초) | 900→700입자를 2~4틱마다 | 동시 약 1~2천, 8초 지속 |
| 7 | Bladework 스트로크 5장/휘두르기 + 원소 스프라이트 | 큰 평면 쿼드 add/blend 다층 | 1타 5~8장, 청룡 1타 스프라이트 40~80 |
| 8 | 스크립트 측 틱당 호출 | 발뭉 ShiftR 틱당 1056회 시도(36 통과), efTrail 모드1 틱당 12~24, dmgfx hp_tag 2틱마다 teleport | 서버 틱 부하 → 클라 패킷 |
| 9 | `FX_BROKEN` 폴백 | 속성 등록이 실패하면 예고판마다 바닐라 파티클 수십 개를 8틱마다 다시 그림 | 원 하나에 최대 48점 × (dur/8) |

#### 7-2. 권장 조치 (구체 수치)

**A. mss (가장 효과가 큼)**
1. `max_particles`를 일괄로 줄인다: 700 → **150**, 540 → 120, 200 이상 → ×0.25. 이에 맞춰 `spawn_rate`도 같은 비율로(예: 14000 → 3000, 933.33 → 200). 128개 파일이 700이다. 생성기(ms_convert.py)에 상한 인자를 두는 것이 가장 쉽다. 예상: 쉐도어RC 동시 20만 → 약 4.4만, 크티아스SL 23만 → 약 5만.
2. msrun.js:31 `BUDGET = 36` → **12** 이미터/틱, 그리고 이미터 대신 **입자 예산**을 두기(이미터마다 `max_particles`를 표로 갖고 틱당 3000입자 넘으면 건너뜀).
3. `variable.size`가 0.8인 blend 11개(`mss_99bb6d381b`, `mss_4a1141021b` 등)는 크기 ×0.5.
4. 수명: 5~10.4초 이미터(`mss_b9298da19d`·`52518897ed`·`d7163e39c8`·`170de669bd`·`8cc805d47d`·`8f0d7c0a48`·`2d064cde3e`·`f5eeeb4a54`·`efd9480965` 등 약 40개)는 active ≤2초, max ≤120.
5. **`총칼SRCPP3`의 1e11 이미터 3종은 active_time을 0.05로** 바꾸거나 msdata에서 해당 fx 5건을 지운다(spawn_rate 0이라 보이는 차이 없음).
6. 1입자 이미터(max 1인 152개, `mss_burst` n=1 2238건): msrun.js:41-48에서 n=1 burst는 **2개 중 1개만** 보내거나, 같은 틱·같은 색 burst를 모아 하나로 합치기.
7. world_rules.js `account()`에서 mss는 `__n` 대신 해당 파티클의 max_particles(표)를 더하도록 고친다. 그래야 자동 단계가 실제로 작동한다. iPad 기본값은 `fx.mode = 4`(장식 35%·중요 80%)를 권장.

**B. Arcania 고유 스킬 파티클**
- `cr_bighead` n 3800 → **1200**, `cr_bigbody` `95×taper+20` → `40×taper+10`, draw를 2틱마다(cheongryong.js:948-952).
- `bh_art_fall` 2400 → 800 (baekho.js:496), `jj_bow` 1400 → 500, 4틱 → 6틱 (jujak.js:567).
- `hr_dome` 900/700 → 350, `hr_sigil` 520 → 200 (heukryong.js:406-408). `hm_dome` 800 → 300 (hyeonmu.js:833).
- `cr_wave` 700/450 → 300/200 (cheongryong.js:613-614).

**C. rpg:fx 엔티티**
- `MAX_FX` 100 → **60**(장식 몫 65 → 35), `FX_PER_TICK` 5 → **3**.
- 땅 판 지름 상한 12블록: FX4.shock/dust, FX.crack, FX.nova에서 `size = Math.min(size, 12)`. brute.big(22/24/20) → 12/12/12, drought.big crack 26 → 12, tornado 지름 14 → 8.
- 한 지점 동시 판 수 제한: STYLE.*.hit에서 `dust`와 `shock` 중 하나만(2→1).
- 플립북 192×1536 → **128×1024**(메모리 약 44% 수준, 95MB → 약 42MB)이나 프레임 8 → 6. 색 변형 8종(`fb_burst_red/blue/…`)은 흰색 1장 + tint로 합치는 것을 검토(머티리얼에 색 변수 필요).

**D. Bladework**
- `strokeArc` 5장 → **3장**(glow 1 + body 1 + hi 1), `elementStroke`의 뒤따르는 복사본 제거(2→1).
- `dustLane` 5개 → 3개, rate 70 → 50. `embers` 6회 → 3회.
- `hitEffects`: 대상이 3명 이상이면 starburst/streak는 첫 대상에만. `critical_hit_emitter`(attack.js:148)는 치명타일 때만.
- `azureSpray` n 계수 0.9 → 0.5, `azureDebris` 조각 수 절반.
- efTrail 모드 1은 6줄 → 3줄(q = 0.4, 0.7, 1.0), 또는 iPad에서는 모드 2(엔티티 1개)를 기본으로.

**E. 공통**
- 두 팩의 player.entity.json을 하나로 합친다(합치지 않으면 한쪽 효과·동작이 아예 안 나옴).
- 미사용 16개(`rpg:fx_*` 11 등)와 무기 12종을 쓰지 않는다면 mss 610개를 빼서 로드·메모리를 줄인다.
- dmgfx.js hp_tag 갱신 2틱 → 4틱(:229), 40틱 전 차원 청소 → 100틱.

---

### 8. 가정과 한계
- 동시 입자 수는 JSON 수치와 스크립트 인자로 계산한 상한 추정이다. 실제로는 시야 밖 컬링, 클라이언트 파티클 설정에 따라 줄 수 있다.
- msdata 모의 실행에서 투사체는 대상에 맞지 않는다고 보았고(적중하면 하위 스펠이 추가됨), 범위 스펠의 대상은 1명으로 두었다. 대상이 많으면 비용은 더 커진다.
- 크기(size)는 Bedrock billboard 기준으로 해석했다(값은 반 폭에 가깝고, 실제 폭은 대략 2배).
- 스크립트 컨텍스트 분리(팩마다 따로)는 Bedrock 스크립트 엔진의 일반적인 동작을 근거로 했고, 이 두 팩에서 직접 실행해 확인하지는 않았다.
- 보조 데이터: `(임시 작업 폴더 — 보존 안 됨)/tools/arc_parts_s.json`, `bw_parts_s.json`(파싱 결과), `mss_life.json`, `refs.json`(참조 표), `sim.py`(스킬 모의 실행).


---

## C. 보스 · 몹 몸동작 분석 (Line Age / Arcania V12.319 원본 + boss2 엔진)

- 원본(읽기 전용 자료): `(원본 압축 해제)/arc/bp`, `(원본 압축 해제)/arc/rp` (이하 `bp/`, `rp/`)
- 새 엔진: `/home/user/Ya/bladework/arcania/add/bp/scripts/boss2.js`, `boss2_defs.js` ~ `boss2_defs_04.js`
- 기획: `/home/user/Ya/bladework/docs/arcania_overhaul.md` 4.0.3 (줄 1507~1513)
- 숫자 단위: 클립 길이는 초(s)와 틱(t, 20t = 1s)을 같이 적는다. "타격 프레임"은 클립 안에서 무기/몸이 앞으로 가장 멀리 간 키프레임 시각.
- 분석 방법: 모든 `rp/animations/*.animation.json`(player/fx/ui/ore/vchest/hpbar/nav 제외)을 파이썬으로 읽어 클립마다 길이·loop·움직이는 뼈·채널별 키 개수·키 시각을 뽑고, 공격 클립 묶음(strike/cast/slam/roar/enrage/death)을 해시해 같은 템플릿끼리 묶었다. 컨트롤러도 보스 이름을 지운 뒤 해시해 비교했다.

---

### 0. 결론 먼저 (10줄)

1. **던전 보스 37종은 실제로 7개 템플릿뿐**이다. 23종이 똑같은 인간형 클립(`strike 0.8 / cast 2.0 / slam 1.4 / roar 2.0 / enrage 2.2 / death 1.2`)을 바이트 단위로 공유하고, 나머지는 네발(6종) · 집게(2종) · 뱀(2종) · 새(2종) · 젤리(1종) · 버섯(1종)이다. 컨트롤러 37개는 이름만 다른 **완전 동일 파일**이다.
2. 모든 던전 보스 클립은 **키 4개짜리 "0 → 자세 → 반대 자세 → 0"** 한 동작이다. 예비(anticipation)는 5~9틱뿐이고 "자세를 붙잡는" 구간이 strike/slam에는 없다. cast/roar/enrage는 "팔 들고 24틱 붙잡기"라서 사실상 같은 몸짓이다.
3. v2 보스 10종이 쓰는 6개 상태 중 **진짜로 구별되는 동작은 2~5개**: 인간형 6종(wolf_valley·old_mine·goblin_cave·x_nether_39·orc_outpost·ruined_village)은 5개, 네발(out_snow)·집게(out_desert)는 사실상 3개, 젤리(meadow)·버섯(shroom_cave)은 2개.
4. 새 엔진은 클립을 "판정 `lead`틱(기본 8) 전"에 튼다(boss2.js:151-152). 템플릿별 실제 타격 프레임은 strike 8~9t, **slam 14~25t**, cast/roar 자세 완성 8~22t 이라서, **클립을 트는 기술 100개(idle 이동기 제외) 중 40개는 몸 타격이 판정보다 3~18틱 늦다**(특히 slam 전부, meadow·shroom_cave·out_desert·out_snow 거의 전부).
5. 예비(wu) 14~40틱 중 몸이 실제로 움직이는 건 마지막 `lead`틱뿐이고 앞 6~48틱은 **idle 숨쉬기 + 흰 섬광**만 보인다 → 몸으로는 텔레그래프가 안 된다.
6. 그로기(80t) · 멈칫(15/21t) · 페이즈 전환용 몸동작은 없다(엔진이 `idle`/`enrage`로만 바꿈). `rpg:phase`는 0~1이라 3페이즈를 못 보낸다.
7. 월드 보스 28종 중 22종은 **기술마다 이름 붙은 전용 클립**(baekho_boss 8개 등)과 기술 이름 enum을 이미 쓴다 → "enum 확장 + 상태마다 클립"은 이 애드온에서 이미 검증된 방식이다. `prism_dragon`은 `*_windup/_hit/_recover` 3단 분할까지 있다(좋은 본보기).
8. 몹 178종은 7개 공유 리그 + 특수 5종. **평타 클립이 맞은 뒤에 재생**되고(mobs.js:143-147 `entityHitEntity` afterEvent), 걷기는 `q.anim_time` 고정 속도(발 미끄러짐), 피격·사망 클립은 아예 없다.
9. 원본 파일을 건드리지 않고 기술 클립을 넣으려면 **같은 identifier의 BP 엔티티·RP 클라이언트 엔티티를 add 팩에서 덮어써야** 한다(정의는 identifier당 하나, 위 팩이 이김). 수작업 복사가 아니라 빌드가 원본 JSON + 패치로 생성하는 방식을 권한다.
10. 권장 신호: `rpg:attack_state` enum을 기존 6개 + `wu, act, rec, move, groggy, flinch, phase, ult` = **14개**(16 한도 안)로 넓히고, `rpg:move`(int 0~31, 기술 번호) + `rpg:seq`(int 0~3, 같은 기술 재시작용)을 추가. 당장(클립 없이) 할 수 있는 일은 **템플릿별 lead 표**로 판정과 타격 프레임을 맞추는 것(엔진만 수정).

---

### 1. 애니메이션 인벤토리

#### 1.1 던전 보스 37종 — 공격 클립 템플릿 묶음

해시 비교 결과(strike/cast/slam/roar/enrage/death 6클립 묶음 기준). `idle`, `walk`, `amb`는 보스마다 다르다(장식 뼈 · 다리 수가 달라서).

| 템플릿 | 보스 | 컨트롤러 |
|---|---|---|
| **A 인간형** (`8de4f0`) | db_abyss, db_cathedral, db_chaos_throne, db_crystal_tomb, db_dead_plain, db_giant_valley, **db_goblin_cave**, db_lake, **db_old_mine**, **db_orc_outpost**, db_out_coast, db_out_island, db_pyramid, db_rift, **db_ruined_village**, db_spare_bronze, db_spare_gatekeeper, db_spare_storm, db_temple, **db_wolf_valley**, db_x_desert_13, db_x_ice_43, **db_x_nether_39** (23종) | 37종 모두 동일 (`move` + `act` 2개) |
| **B 네발** (`08d982`) | db_bamboo, db_moon_forest, db_out_east, **db_out_snow**, db_spare_bonehound, db_spare_lion (6) | 〃 |
| **C 집게** (`8d2a26`) | **db_out_desert**, db_spare_crab (2) | 〃 |
| **D 뱀/벌레** (`44ff6a`) | db_deep_cave, db_ruins (2) | 〃 |
| **E 새/용** (`dedd32`) | db_dragon_nest, db_spare_thunderbird (2) | 〃 |
| **F 젤리** (`2a4f6c`) | **db_meadow** (1) | 〃 |
| **G 버섯** (`bf0e80`) | **db_shroom_cave** (1) | 〃 |

굵게 = boss2 v2 정의가 있는 10종.

##### 템플릿 A 인간형 — 키프레임 (예: `rp/animations/db_old_mine.animation.json`)

| 클립 | 길이 | loop | 뼈 · 키 | 예비 정점 | 타격/완성 | 성격 |
|---|---|---|---|---|---|---|
| idle | 무한 | true | body(p,s) head arm_l fore_l arm_r fore_r — 모두 Molang 사인 | — | — | 숨쉬기 |
| walk | 무한 | true | body leg_l leg_r arm_l arm_r — `q.anim_time*300` 사인 ±28° | — | — | 고정 속도 걸음 |
| strike | 0.8s/16t | 1회 | arm_r(4키) fore_r(3) body(4) | 0.25s(5t) arm_r −150° | **0.45s(9t)** arm_r +35°, body y −25° | 오른팔 한 번 휘두르기 |
| slam | 1.4s/28t | 1회 | arm_l arm_r body(r,p) | 0.45s(9t) 두 팔 −175°, body +3px | **0.70s(14t)** 팔 −20°, body −2px | 두 팔 내려찍기 |
| cast | 2.0s/40t | 1회 | arm_l arm_r head body.p | 0.40s(8t) 두 팔 −150° ±25° | 8~32t 붙잡기 | 두 팔 들어 올리기 |
| roar | 2.0s/40t | 1회 | arm_l arm_r head body.r | 0.40s(8t) 팔 −40°/±60° 벌림, 머리 −35° | 8~32t 붙잡기 | 팔 벌리고 젖히기 |
| enrage | 2.2s/44t | 1회 | arm_l arm_r body head | 0.50s(10t) 팔 −170° | 10~36t 붙잡기 | cast의 큰 버전 |
| death | 1.2s/24t | hold_on_last_frame | body(r 3키, p 2키) | — | 1.2s body −88° 뒤로 쓰러짐 | |
| amb | 무한 | true | 망토/치마/날개/궤도 장식 사인, `p2_*` | — | — | 상시 층 |

- **무기 뼈를 직접 움직이는 클립이 없다.** 무기는 `fore_r` 자식(`weapon`/`pick`, `geo`에서 확인)이라 팔에 끌려갈 뿐이고, `jaw`, `tail`, `wing_*`, 다리는 공격 클립에서 한 번도 안 움직인다(다리 고정 → 내려찍기에도 무릎을 안 굽힘).
- strike는 항상 **오른팔 하나**. goblin_cave(쌍단검 `weapon_l`), orc_outpost(북 `drum`), x_nether_39(화로 `brazier`)의 고유 소품도 기술 중 움직이지 않는다.
- cast·roar·enrage는 "8~10t에 팔 들고 24~26t 붙잡고 8t에 내림" — 구분은 팔 각도뿐.

##### 템플릿 B 네발 (`db_out_snow` 등, 뼈 body leg_fl/fr/bl/br head jaw tail wing_l/r)

| 클립 | 길이 | 키 시각 | 내용 |
|---|---|---|---|
| strike | 16t | head −25° @4t → +25° @8t, jaw 35° @4t, leg_fl −70° @4t → +20° @8t | 물기 + 앞발 |
| slam | 28t | body −35° @8.4t → −7° @17t(**0 아래로 안 내려감**), head/jaw 8~22t 벌림, 앞다리 −60° @8t | "일어서기"만 있고 내려찍기 없음 |
| cast / roar / enrage | 40/40/44t | body −15° / −25° / −40° @12~13t 붙잡기, 머리 −30° 턱 40° | 같은 몸짓, 기울기만 다름 |
| death | 24t | body z +85° (옆으로 쓰러짐) | |

##### 템플릿 C 집게 (`db_out_desert`, 뼈 body head crown leg_l1~4 leg_r1~4 claw_l claw_r tail eggs)

| 클립 | 길이 | 키 시각 | 내용 |
|---|---|---|---|
| strike | 16t | claw −35° @4t → +10° @8t, **tail −40° @5t → +45° @9t** | 집게 + 꼬리 동시 |
| slam | 28t | body −22°/+3px @8t → +8°/−1px @**20t**, 집게·앞다리 8~22t 들기 | 들었다 내려놓기 |
| cast = roar | 40t | 두 클립 **키 값까지 완전 동일** (body −22° 붙잡기) | 1개로 계산 |
| enrage | 44t | cast를 1.1배 늘인 것 | |
| death | 24t | body z 180°, y +8px (뒤집힘) | |

##### 템플릿 F 젤리 (`db_meadow`, 뼈 root body core head cape_0~3 scepter crown2 minions — **팔 없음**)

- 공격 클립 5개 모두 **body의 scale/position만** 움직인다(찌그러짐 1.25/0.7 → 늘어남 0.85/1.3).
- strike 16t(찌그러짐 5t, 늘어남 9t), cast/roar 40t(12t/22t), enrage 44t, slam 28t(찌그러짐 8t, **점프 최고점 15t, 높이 6px ≈ 0.5블록**).
- 시간 정규화 해시로 strike = cast = roar = enrage(같은 모양을 늘인 것), slam만 다름 → **구별 동작 2개**. `scepter`(왕홀)은 body 자식인데 어떤 클립도 안 움직인다 → "왕홀 톡톡"이 몸 출렁임으로만 보인다.

##### 템플릿 G 버섯 (`db_shroom_cave`, 뼈 root body head arm_l arm_r cape_0~2 weapon orbit)

- 젤리 템플릿 + `arm_l/arm_r` −120° 들기. strike: 팔 5t에 들고 **13t까지 붙잡은 뒤 16t에 내림**(=실제 휘두름이 13~16t), slam: 팔 8t~22t 붙잡고 28t에 내림, 점프 최고점 15t.
- 정규화 해시로 strike = cast = roar = enrage, slam만 다름 → 구별 동작 2개.

##### 템플릿 D 뱀 · E 새 (v2 대상 아님, 요약)

- D (`db_deep_cave`, `db_ruins`; seg_1~5 tail head jaw lure): strike = seg_4/seg_5 +25° @5t → −30° @9t + jaw. cast/roar 동일 키. 구별 3개.
- E (`db_dragon_nest`, `db_spare_thunderbird`; neck head jaw wing_l/r leg_l/r tail eggs): 날갯짓 키 5개(0.24/0.4/0.6s)로 strike, 나머지는 같은 모양. 구별 3개.

##### 컨트롤러 (37종 동일, 예: `rp/animation_controllers/db_old_mine.animation_controllers.json`)

```
controller.animation.rpg.<key>.move   (줄 4)  initial idle
  idle  [idle]  → walk: q.modified_move_speed > 0.05 ; → dead: !q.is_alive   blend 0.25
  walk  [walk]  → idle: q.modified_move_speed <= 0.05 ; → dead               blend 0.25
  dead  [death]
controller.animation.rpg.<key>.act    (줄 42) initial none
  none  (클립 없음) → strike/cast/slam/roar/enrage: q.property('rpg:attack_state') == '<x>'
  <x>   [<x>]  → none: q.property('rpg:attack_state') != '<x>'           blend 0.15
```

- RP 엔티티 `scripts.animate = ["move","act","amb","rpg_hpbar"]`(예: `rp/entity/db_old_mine.entity.json`). **move와 act가 동시에 돈다** → 공격 클립은 idle/walk 위에 *더해진다*(Bedrock은 같은 뼈 회전을 합산). 걷는 중 strike가 나가면 다리 흔들기 + 팔 휘두르기가 섞이고, idle의 팔 사인(±4°)도 공격 중 계속 더해진다. amb(망토·날개)도 끄지 않는다.
- `act`의 각 상태는 `!= '<x>'`일 때만 빠진다 → **같은 값을 다시 넣으면 클립이 다시 시작되지 않는다**. 사이에 `idle`이 최소 1틱 끼어야 재생된다(아래 2.3 참고).
- 렌더 컨트롤러 `controller.render.rpg_dboss`(`rp/render_controllers/rpg_dboss.render_controllers.json:19`): `p2_*` 뼈 보이기 = `q.property('rpg:phase') == 1`. 2페이즈 장식(`p2_aura/p2_crown/p2_wings`)이 여기에 걸려 있다.

#### 1.2 월드 보스 28종

| 키 | 뼈 수 | enum 값 수 | 클립(길이 s) | 구별 동작 | 비고 |
|---|---|---|---|---|---|
| baekho_boss | 32 (jaw, ear, 4다리×3마디, tail_1~12) | 9 | claw_combo 1.4, pounce 1.8, roar 2.2, shadow_step 1.2, sky_paw 2.4, enrage 2.0, blade_storm 2.5, golden_paw 2.8 | 8 | 키 4~7개, 기술 전용. 단일 컨트롤러 |
| cheongryong | 91 (fly, wing, neck_a~c, tail_a~c, 다리 12) | 8 | thunder_call 2.4, tidal_breath 2.6, dive_strike 2.2, storm_coil 2.6, pearl_shield 2.0, enrage 2.0, dragon_cannon 3.0 + legs(루프) | 7 | `rpg:moving` bool(bosses.js:2049-2051) |
| heukryong / hwangryong | 91 | 10 | 청룡 7클립 + sky_roar 2.6, tail_whip 2.0 (+ heuk: seals) | 9 | 청룡 클립 공유 |
| jujak_boss | 29 | 8 | feather_rain 2.0, fire_dive 2.2, wing_gust 1.6, sun_orb 3.6, rebirth 6.0, enrage, phoenix_wings 2.8 | 7 | |
| hyeonmu_boss | 17 | 8 | shell_slam 2.2, snake_strike 1.6, water_prison 2.4, shell_spin 3.0, hex_barrier 2.6, enrage, glacier 3.3 | 7 | |
| dochul | 22 | 7 | devour 3.0, gorge 2.6, regurgitate 2.2, horn_charge 2.0, ground_pound 2.4, enrage | 6 | |
| dokkaebi | 19 (forearm, hand, club, jaw) | 7 | club_slam 1.8, gold_tap 2.2, grab 1.8, foxfire 2.0, clone 2.0, enrage | 6 | club_slam: 예비 0.7s(14t), 타격 0.95s(19t) — 가장 좋은 예비 |
| goblin_king | 16 | 6 | club_slam 1.8, bomb_toss 1.6, goblin_call 2.2, spin_whirl 3.0, enrage | 5 | club_slam 키가 dokkaebi와 동일 |
| fallen_knight | 16 (forearm, hand, sword) | 7 | sweep 1.6, overhead 1.8, lunge 1.6, parry 3.0, judgement 2.6, enrage | 6 | |
| elf_queen | 18 | 7 | aim_shot 1.6, sky_volley 2.0, backflip 1.4, root_bind 2.0, moon_rite 3.0, enrage | 6 | |
| gumiho | 32 (꼬리 9×2) | 7 | foxfire 2.2, fox_bite 1.4, tail_lash 1.6, blink 1.2, orb_drain 3.0, enrage | 6 | |
| gangcheol | 31 | 8 | heat_breath 2.4, sand_storm 2.0, drought 2.2, tail_sweep 1.8, charge 1.8, roar 2.4, enrage | 7 | |
| qiongqi | 33 | 7 | claw_combo 1.4, pounce 1.8, quill_volley 1.8, wing_gust 1.6, roar 2.2, enrage | 6 | |
| taowu | 30 | 7 | tusk_charge 1.8, upheaval 2.2, hair_whip 1.8, bite 1.4, roar 2.2, enrage | 6 | |
| hundun | 43 | 7 | pulse 1.8, tendril 1.8, warp 2.0, smoke 2.6, devour_void 2.6, enrage | 6 | |
| imugi | 21 (seg_1~15) | 7 | strike 1.6, water_spout 2.0, tail_slam 1.8, venom 2.0, burrow 2.4, enrage | 6 | |
| skeleton_lord | 88 | 7 | spell_knockback 0.96, bone_spear 1.6, summon_dead 2.4, crystal_prison 2.0, soul_storm 3.6, enrage | 6 | 외부 제작(키 12개) |
| prism_dragon | 56 (발가락·눈꺼풀까지) | 12 | breath_charge 0.8 / breath_fire 0.9, slam_windup 0.9 / slam_hit 0.25 / slam_recover 0.55, nova_windup 1.1 / nova_burst 0.45, tail_windup 0.7 / tail_sweep 0.45 / tail_recover 0.5, enrage 1.4, death 2.2 + 외부 클립(trot, flight, glide, takeoff, landing, bite, tail_swipe, guard…) | 12 | **예비/타격/회수 분할의 본보기**. 컨트롤러가 `q.any_animation_finished`로 회수→idle |
| frost_giant, lich_king, lava_lord, swamp_witch, demon_lord, bandit_chief | 12~14 | 6 | strike 0.55, cast 1.6, slam 1.2, roar 2.0, enrage 2.0 (6종 **동일 키**) | **3** (roar = enrage 바이트 동일, cast·slam은 같은 모양을 늘인 것) | strike 예비 0.18s(3.6t)! |
| kraken | 3 (root body orbs) | 6 | strike 0.5 … body scale만 | 2 | 촉수 뼈 없음 |
| spider_queen, storm_griffon | 14 / 11 | 6 | strike 0.5, cast 1.6, slam 1.2, roar 2.0, enrage 2.0 | 2~3 | |

- 월드 보스 컨트롤러(`frost_giant` 계열 9종 동일, `baekho_boss` 등)는 **단일 컨트롤러**: `default` 상태가 `[{idle: speed<=0.02},{walk: speed>0.02}]` 블렌드 목록이고, 공격 상태가 이를 *대체*한다(던전 보스처럼 더해지지 않음). 상태 사이 직접 전이 + `== 'idle'`로 복귀, blend 0.15.
- 원래 bosses.js 기술 `dur`(26~74t)는 클립 길이(24~72t)와 거의 맞게 만들어져 있다(예: baekho claw_combo dur 34t / 클립 28t, sky_paw 56t / 48t).

#### 1.3 기타 엔티티 클립

- `rpg_training_dummy`: `hit` 0.6s — 컨트롤러가 **`query.hurt_time > 0`** 으로 전이(`rp/animation_controllers/rpg_training_dummy.animation_controllers.json:7`). BP 속성 없이 피격 반응을 내는 선례.
- `baekho`(펫): 걷기가 **`q.modified_distance_moved*48`** 기반(`rp/animations/baekho.animation.json:140`) — 발 미끄러짐이 없는 유일한 걷기.
- `rpg_w3d_moves`, `rpg_npc`는 플레이어 무기/NPC용(범위 밖).

---

### 2. BP 엔티티 · 스크립트

#### 2.1 BP 엔티티 (`bp/entities/db_*.json`, 예: `db_old_mine.json`)

| 항목 | 값 (줄) |
|---|---|
| `rpg:attack_state` | enum `idle, strike, cast, slam, roar, enrage`, default idle, **client_sync true** (줄 10) |
| `rpg:phase` | int [0,1], client_sync true (줄 23) — p2 장식 전용 |
| `rpg:mood` | int [0,3], client_sync **false** (클라에서 못 읽음) |
| `rpg:hpshow` | bool, client_sync true |
| 이동 | `movement 0.24`, `movement.basic`, `navigation.walk`, `jump.static`, `knockback_resistance 1.0`, pushable false |
| 공격 | `minecraft:attack damage 21` + `behavior.melee_attack`(rpg:calm 줄 189, rpg:angry 줄 219). 바닐라 근접에는 **클립이 없다**(컨트롤러에 `q.is_delayed_attacking` 등 없음). 설계서 7.1b: 바닐라 근접 피해는 Bladework가 지움 |
| 묶음/이벤트 | `rpg:attack_lock`(movement 0, 줄 142) ← `rpg:lock_for_attack` / `rpg:unlock_after_attack`(줄 240~250). `rpg:calm/angry/pacify` |
| 크기 | `collision_box` 아래 표. `minecraft:scale` 없음 — 크기는 RP `scripts.scale`(1.13~1.7)로만 키운다 → **히트박스와 보이는 몸이 따로 논다** |

던전 보스 37종 모두 같은 속성 4개 · 같은 이벤트. 월드 보스는 `rpg:phase` 대신 기술 이름 enum(6~12개), 용 3종은 `rpg:moving` bool, heukryong은 `seal_0~3` bool 추가, `prism_dragon`은 12개 enum + `minecraft:scale 0.78`.

#### 2.2 원본 스크립트 (`bp/scripts/bosses.js`, `dbosses.js`)

- `getState`/`setState` (bosses.js:1842-1848): idle→비idle이면 `rpg:lock_for_attack`, 반대면 `unlock` 이벤트 후 `setProperty("rpg:attack_state", s)`.
- `runSkill` (bosses.js:1949-1957): `setState(k.anim)` → `k.run(c)` 즉시 실행 → `later(k.dur)` 뒤 아직 같은 anim이면 idle. **클립 시작 = 기술 시작**, 클립 길이와 무관하게 `dur`틱 붙잡음.
- 던전 표 기술(dbosses.js:76-114): `leap→slam dur 40`, `fan→strike 34`, `pull→cast 44`, `cross→slam 40`, `wall→slam 46`, `volley→cast 60`, `heal→cast 60`, `summon→roar 40`(줄 27), 궁극 `roar dur 100`(줄 215). 예: `fan` 텔레그래프(teleLine) 16틱 vs strike 타격 프레임 9t → 원본에서도 몸이 판정보다 7틱 먼저 휘둘렀다. `leap`은 slam(타격 14t)을 틀고 판정은 22t.
- `enrage` (bosses.js:1958-1976): `enrage` 상태 40t + `rpg:phase 1`.
- `groggy` (bosses.js:1997-2005): `idle` + lock 120t — 몸동작 없음.

#### 2.3 새 엔진 (`add/bp/scripts/boss2.js`)

- `setAnim` (줄 117): `setProperty("rpg:attack_state", s)` 만. lock은 `lockBody`(줄 118)가 따로.
- `startMove` (줄 141-154): `wu = max(2, m.wu + extra + teach)`, `lead = min(wu, m.lead ?? 8)`, `later(max(1, wu − lead), setAnim(m.anim ?? "strike"))`. 즉 **예비 앞부분(wu − lead틱)은 property가 idle** → idle/walk 클립 + 흰 섬광만 보인다.
- `endMove` (줄 155-): 회수가 끝나면 `setAnim("idle")`. 회수 길이(10~40t)는 클립 길이와 무관 → strike(16t)는 판정 +8t에 끝나고 나머지 회수 6~24t는 **idle 자세로 멈춰 서 있음**.
- 연계(`b.q`)에서 다음 기술은 `b.next = t + 1` → 다음 `startMove` → `later(max(1, wu−lead))`. **chain + wu ≤ lead인 기술(goblin P1c `wu 6 lead 6`, out_desert HOLD `wu 2`, out_snow BITE `wu 2`)은 idle 1틱 뒤 같은 strike를 다시 넣는다.** 서버에서는 2틱이 다르지만 클라 패킷이 한 프레임에 묶이면 `act` 컨트롤러가 `!= 'strike'`를 못 보고 클립이 재시작되지 않을 수 있다(보장 없음).
- `groggy` (줄 225-238): `attack_state = idle` + lock 80t, 효과는 파티클·타이틀. **몸동작 없음.**
- `flinch` (줄 239-252): 기술 중이면 `idle`로 끊고 lock 15/21t. **멈칫 클립 없음** — 예비 클립이 blend 0.15s로 풀릴 뿐.
- `phaseTurn` (줄 254-): `rpg:phase = min(1, to−1)`(3페이즈 = 2페이즈와 구분 불가), `attack_state = enrage`(44t 클립) + 무적 40t.
- 이동기(`anim: "idle"`, DASH/BF/SS/RUN/CIR/GL 등)는 순간이동·lerp로 몸을 옮긴다 → move 컨트롤러가 `q.modified_move_speed`를 보고 **walk 클립을 고정 속도로 튼다**(미끄러지는 대시가 "걷기"로 보임).

`anim` 사용 횟수(defs 4파일): strike 39, roar 23, cast 22, slam 22, idle 17.

---

### 3. 보스별 표

#### 3.1 v2 보스 10종 — 리그 · 클립 · 구별 동작

| 보스 | 템플릿 / geometry | 뼈 (주목할 뼈) | 충돌 상자 · RP scale | 공격 클립 길이 (t) | 6상태 중 구별 동작 |
|---|---|---|---|---|---|
| db_meadow 젤리 왕 푸딩 | F `geometry.rpg.db_meadow` | 11 · 큐브 74 (scepter, crown2, minions, cape_0~3; 팔·다리 없음) | 2.5×2.69 · 1.33 | strike 16, cast 40, slam 28, roar 40, enrage 44 | **2** (출렁 / 점프) |
| db_shroom_cave 포자 군주 | G `geometry.rpg.db_shroom_cave` | 10 · 69 (arm_l/r, weapon←arm_r, orbit, cape_0~2) | 2.5×2.7 · 1.28 | 16/40/28/40/44 | **2** (팔 들기 / 팔 들고 점프) |
| db_wolf_valley 트롤 굴바 | A | 18 · 115 (jaw, weapon←fore_r, boulder←fore_l, tail, wing) | 2.28×3.41 · 1.2 | 16/40/28/40/44 | 5 |
| db_old_mine 석탄 심장 골렘 | A | 16 · 99 (pick←fore_r, wheel←fore_l, core, frags) | 1.55×3.42 · 1.18 | 〃 | 5 |
| db_goblin_cave 니블 | A | 23 · 121 (weapon←fore_r, **weapon_l←fore_l**, jaw, sack, pauld) | 1.88×3.42 · 1.5 | 〃 | 5 (왼손 단검 미사용) |
| db_x_nether_39 | A | 23 · 97 (weapon←fore_r, brazier, orbit, skirt_0~7) | 1.49×3.42 · 1.17 | 〃 | 5 |
| db_orc_outpost 우르그 | A | 19 · 126 (weapon←fore_r, drum, jaw, pauld) | 2.2×3.95 · 1.19 | 〃 | 5 (북 미사용) |
| db_ruined_village 허수아비 | A | 23 · 81 (weapon←fore_r 낫, crow_l/r, skirt_0~7) | 1.41×3.43 · 1.13 | 〃 | 5 |
| db_out_desert 전갈 여왕 | C `geometry.rpg.db_out_desert` | 16 · 112 (claw_l/r, tail, leg_l1~r4, eggs, crown) | 2.5×3.43 · 1.35 | strike 16, slam 28, cast=roar 40, enrage 44 | **3** |
| db_out_snow 설원 짐승 | B `geometry.rpg.db_out_snow` | 11 · 114 (jaw, tail, leg ×4, wing) | 1.7×3.41 · **1.7** | 16/40/28/40/44 | **3** (물기 / 일어서기 3단계) |

공통: `move`+`act` 컨트롤러, `amb` 상시 층, 템플릿 A의 tail/wing 뼈는 amb 사인만, jaw는 공격 중 안 움직임.

#### 3.2 v2 기술 ↔ 클립 타이밍 (엔진 lead 규칙 적용)

계산: 클립 시작 = 판정 `lead`틱 전. **차이 = 클립 타격(또는 자세 완성) 프레임 − lead**. `+`면 몸이 판정보다 늦게 친다(맞은 뒤에 휘두름 = 텔레그래프 거짓), `−`면 일찍 친다. ±2 이내를 OK로 봤다. "idle 예비" = 몸이 idle로 서 있는 틱 수(wu − lead). orc_outpost의 `urgMoves(ph)`(boss2_defs_03.js:525-593)는 1페이즈 박자 B=14로 계산.

**db_meadow (boss2_defs.js:104-)** — 템플릿 F (strike 9t, slam 15t, cast/roar 늘어남 22t)

| 기술 | anim | wu | lead | idle 예비 | 차이 |
|---|---|---|---|---|---|
| P2/P2b 왕홀 톡톡 (115,117) | strike | 10/8 | 8 | 2/0 | OK (단, 왕홀은 안 움직임) |
| P3 출렁 파동 (119) | roar | 16 | 6 | 10 | **+16** |
| P4 깔고 앉기 (122) | slam | 16 | 8 | 8 | **+7** (점프 최고점에서 판정) |
| CAPE 망토 털기 (125) | strike | 8 | 8 | 0 | OK |
| S1 끈적이 방울 (128) | cast | 14 | 8 | 6 | **+14** |
| S2 분열 (136) | roar | 16 | 8 | 8 | +14 |
| U 젤리 소나기 (140) | roar | 40 | 8 | 32 | +14, 클립 40t < act 88t |

**db_shroom_cave (boss2_defs_02.js:106-)** — 템플릿 G (strike 실제 휘두름 13~16t, slam 팔 내림 22~28t)

| 기술 | anim | wu | lead | idle 예비 | 차이 |
|---|---|---|---|---|---|
| P1 지팡이 휘두르기 (118) | strike | 10 | 8 | 2 | **+7** |
| P2 지팡이 찍기 (120) | slam | 14 | 10 | 4 | **+15** |
| P3 포자 내뿜기 (123) | cast | 16 | 6 | 10 | +6 |
| S1 버섯 터뜨리기 (127) | cast | 14 | 8 | 6 | +4 |
| S2/S2F 깊은 들숨 (134,137) | roar | 22 | 4 | 18 | +8 |
| COUGH 사레 (139) | slam | 56 | 56 | 0 | 반응(클립 28t 뒤 28t idle) |
| S3 새싹 깨우기 (140) | cast | 16 | 8 | 8 | +4 |
| CAPE (151) | strike | 4 | 4 | 0 | **+11** |
| U 포자 폭풍 (154) | roar | 36 | 8 | 28 | +4 |

**db_wolf_valley (boss2_defs_02.js:269-)** — 템플릿 A (strike 9t, slam 14t, cast/roar 8t)

| 기술 | anim | wu | lead | idle 예비 | 차이 |
|---|---|---|---|---|---|
| P1a/P1b 곤봉 (274,275) | strike | 16/10 | 8 | 8/2 | OK |
| P2 짓밟기 (277) | slam | 14 | 8 | 6 | **+6** (다리는 안 움직임 — 짓밟기인데 팔로 내려찍음) |
| P3 물어뜯기 (282) | strike | 12 | 8 | 4 | OK (jaw 미사용 — 물기인데 팔 휘두름) |
| P4 어깨 들이받기 (284) | strike | 20 | 6 | 14 | +3 |
| BSW 등 뒤 휘두르기 (287) | strike | 10 | 8 | 2 | OK (뒤 판정인데 앞 휘두름) |
| S1 바위 던지기 (290) | cast | 22 | 6 | 16 | OK (던지는 동작 없음, 두 손 들기) |
| S2 땅 가르기 (297) | slam | 18 | 8 | 10 | +6 |
| S3 재생 / CHOKE (320,332) | cast/slam | 50/46 | 99→wu | 0 | 반응 |
| U 산사태 (333) | roar | 40 | 8 | 32 | OK |

**db_old_mine (boss2_defs_02.js:437-)** — 템플릿 A

| 기술 | anim | wu | lead | idle 예비 | 차이 |
|---|---|---|---|---|---|
| P1 곡괭이 내려찍기 (440) | slam | 22 | 10 | 12 | **+4** |
| P2a/P2b 가로베기 (442,443) | strike | 16/10 | 8 | 8/2 | OK |
| P3 주먹 밀치기 (444) | strike | 12 | 8 | 4 | OK |
| S1 광차 돌진 (446) | strike | 20 | 4 | 16 | +5 (돌진 자세 없음) |
| S2 숯불 낙하 (470) | cast | 20 | 6 | 14 | OK |
| S3 화로 분출 (477) | roar | 24 | 8 | 16 | OK |
| VENT / COOL (484,487) | cast | 10/20 | 4 | 6/16 | +4 |
| OVER 과열 (489) | slam | 86 | 86 | 0 | 반응(28t 뒤 58t idle) |
| U 갱도 붕괴 (494) | roar | 60 | 12 | 48 | −4 (자세 유지 중이라 무해) |

**db_goblin_cave (boss2_defs_03.js:170-)** — 템플릿 A

| 기술 | anim | wu | lead | idle 예비 | 차이 |
|---|---|---|---|---|---|
| LAUGH 금화 세기 (180) | roar | 2 | 2 | 0 | (반응) |
| P1 쌍단검 난도질 (185) | strike | 12 | 8 | 4 | OK, 하지만 act 10t 동안 1회 휘두름 |
| P1c (187) | strike | 6 | 6 | 0 | +3, chain 재시작 위험 |
| P2 미끄러져 찌르기 (189) | strike | 16 | 8 | 8 | OK(미끄러짐은 walk 클립) |
| P3 단검 회전 (193) | strike | 14 | 8 | 6 | OK(회전 없음) |
| TURN 홱 돌아 찌르기 (195) | strike | 8 | 6 | 2 | +3 |
| S1/S1b 단검 세 자루 (199,200) | cast | 14 | 8 | 6 | OK(던지기 없음) |
| S2 뒤통수 치기 (201) | slam | 22 | 6 | 16 | **+8** |
| S3 폭탄 / S4 졸개 (218,221) | cast/roar | 18/20 | 8 | 10/12 | OK |
| U (224) | roar | 40 | 8 | 32 | OK |
| DASH/BF/SS/LOOT (174-182) | idle | — | — | — | 이동 클립 없음(walk/정지) |

**db_x_nether_39 (boss2_defs_03.js:363-)** — 템플릿 A: P2 화로 흔들기(391) slam **+6**. 나머지 11개(P1 찌르기 388, SKIRT 394, HOP 371, RELIT 385, S1/S1s 398/401, S2 408, S3 423, S4 432, U 435) OK. 단 brazier·skirt 판정 기술(SKIRT 잿불 쓸기)이 오른팔 휘두르기로 나옴.

**db_orc_outpost (boss2_defs_03.js:525-598, B=14/12/10)** — 템플릿 A: `hammer`(535, slam, wu 2B) **+6**, S4 대기 천둥(580, slam wu 4B) **+6**. P2 가로 2연(547)은 act B+4=18t 동안 두 번 쳐야 하는데 strike 1회(16t). DRUM 북 치기(558)·S2 전쟁 북(568)은 북을 안 침. 나머지 OK.

**db_ruined_village (boss2_defs_04.js:174-)** — 템플릿 A: P4 짚더미 내려찍기(208) slam **+4**, U 까마귀 폭풍(242) roar lead 20 −12(자세 유지라 무해). 나머지 8개 OK. P2 "되돌려 올려베기"(202)는 같은 strike 클립이라 내려베기와 구분 불가.

**db_out_desert (boss2_defs_04.js:386-)** — 템플릿 C (claw 8t, tail 9t, slam 20t, cast/roar 12t)

| 기술 | anim | wu | lead | idle 예비 | 차이 |
|---|---|---|---|---|---|
| P2 집게 잡기 (394) | slam | 24 | 10 | 14 | **+10** |
| HOLD (396) | strike | 2 | 2 | 0 | +7 (잡은 채 흔들기 클립 없음) |
| P3 독침 찌르기 (404) | strike | 20 | 6 | 14 | +3 (집게도 같이 휘두름) |
| STUCK 박힌 꼬리 (411) | slam | 2 | 2 | 0 | +18 (꼬리 박힘 자세 없음) |
| P5 다리 짓밟기 (413) | slam | 12 | 8 | 4 | **+12** |
| S2 새끼 부르기 (417) | roar | 20 | 8 | 12 | +4 |
| U 모래 폭풍 (420) | roar | 60 | 30 | 30 | −18 (자세 유지, 무해) |

**db_out_snow (boss2_defs_04.js:552-)** — 템플릿 B (bite 8t, slam "내려옴" 17t, cast/roar 12t)

| 기술 | anim | wu | lead | idle 예비 | 차이 |
|---|---|---|---|---|---|
| P2 물어 흔들기 (567) | strike | 22 | 12 | 10 | −4 (물기가 판정 4t 전에 끝남) |
| BITE (570) | strike | 2 | 2 | 0 | +6 (흔들기 클립 없음) |
| P3 일어서 내려찍기 (579) | slam | 24 | 10 | 14 | **+7**, 게다가 slam은 0° 아래로 안 내려옴 |
| P4 몸통 박치기 (586) / KICK 뒷발 (590) | strike | 14/10 | 8 | 6/2 | OK (뒷발인데 앞발+머리) |
| S1 덮치기 (594) | slam | 20 | 10 | 10 | +7 |
| SINK 얼음이 깨졌다 (603) | roar | 2 | 2 | 0 | +10 (허우적 클립 없음, roar 40t 뒤 60t idle) |
| S2 얼음 포효 (610) | roar | 20 | 12 | 8 | OK |
| S3 고드름 낙하 (613) | slam | 18 | 8 | 10 | +9 |
| U 눈사태 (621) | roar | 40 | 30 | 10 | −18 (무해) |
| RUN/CIR/SNIFF | idle | — | — | — | 이동 클립 없음 |

**집계(반응·이동 제외)**: meadow 5/8 늦음, shroom_cave 9/9 늦음, wolf_valley 3/9, old_mine 4/10, goblin_cave 4/12, x_nether_39 1/12, orc_outpost 2/10, ruined_village 1/10, out_desert 6/7, out_snow 5/10. 늦음 ≥ +6틱(0.3초, 받아치기 창보다 큼)인 기술: **meadow P3·P4·S1·S2·U, shroom P1·P2·P3·S2·CAPE, out_desert P2·HOLD·STUCK·P5, out_snow P3·S1·S3·SINK·BITE, 인간형 slam 전부(wolf P2·S2, goblin S2, nether P2, orc hammer·S4)**.

#### 3.3 텔레그래프로 못 쓰는 보스 (강조)

1. **db_meadow** — 팔·무기 움직임이 전혀 없고(scepter 고정), 모든 상태가 같은 출렁임. 방향·사거리를 몸으로 알릴 수 없다. "그림자를 보고 굴러라"(4.1 첫 보스)의 주 텔레그래프는 바닥 표시뿐.
2. **db_shroom_cave** — strike/slam 모두 "팔 들고 붙잡다가 끝에 내림" 구조라 타격이 클립 끝(13~28t)에 있어 lead 8~10과 7~15틱 어긋남. cast/roar/strike가 같은 팔 들기.
3. **db_out_desert** — slam 타격 20t, 꼬리·집게가 한 클립에 묶여 "집게냐 독침이냐"를 구분 못 함(이 보스의 핵심 읽기).
4. **db_out_snow** — slam이 내려찍지 않는 "일어서기"뿐, 물기 4t 예비. scale 1.7로 가장 커서 어긋남이 가장 잘 보인다.
5. **인간형 6종의 slam 계열** — 예비 정점 9t, 타격 14t인데 lead 기본 8 → 팔이 머리 위에 있을 때 판정. strike는 예비 정점 5t(0.25s)뿐이라 wu 16~22 기술의 앞 8~14틱은 idle.

월드 보스 중 `frost_giant` 계열 6종(strike 예비 3.6t, roar=enrage)과 `kraken`(뼈 3개, scale만)은 v2로 옮길 때 같은 문제가 더 심하다. 반대로 `dokkaebi`·`goblin_king` club_slam(예비 14t 유지 후 19t 타격), `fallen_knight` overhead(14t→19t), `prism_dragon` 분할 클립은 그대로 텔레그래프로 쓸 만하다.

---

### 4. 몹 리그

#### 4.1 공유 리그와 사용 몹 (rp/entity/m_*.entity.json 181개)

| 리그 (컨트롤러) | 몹 수 | 예 | RP scale 범위 | 클립 (길이) |
|---|---|---|---|---|
| mob_biped | 87 | m_abyss_knight, m_bandit, m_goblin_grunt, m_mummy, m_orc_shaman, m_hill_giant… | 0.74~1.2 | idle, walk, attack 0.55, skill 1.0 |
| mob_quad | 33 | m_brown_bear, m_frost_wolf, m_giant_boar, m_marsh_croc, m_ore_copper/iron/silver… | 0.86~1.16 | idle, walk, attack 0.5, skill 1.0 |
| mob_flyer | 19 | m_ash_bat, m_canyon_wyvern, m_gale_harpy, m_vulture… | 0.7~1.68 | idle, walk, attack 0.5, skill 1.0 |
| mob_spider | 15 | m_armor_crab, m_bone_spider, m_sand_scorpion, m_scarab… | 0.61~1.68 | idle, walk, attack 0.5, skill 1.0 |
| mob_wisp | 15 | m_cloud_spirit, m_ice_wisp, m_jellyfish, m_skull_swarm… | 0.83~1.41 | idle, walk, attack 0.5, skill 1.0 |
| mob_serpent | 4 | m_ancient_snake, m_bamboo_viper, m_fire_salamander, m_sky_serpent | 1.01~1.53 | idle, walk, attack 0.5, skill 1.0 |
| mob_slime | 3 | m_chaos_blob, m_green_slime, m_lava_slime | 0.77~1.73 | idle, walk, attack 0.5, skill 1.0 |
| mob_s_skeleton / s_templar / s_troll / s_golem / s_succubus | 각 1 | m_dead_traveler, m_fallen_templar, m_moss_troll, m_redstone_golem, m_succubus | 1.0 | 외부 제작 클립: troll attack 2.0s(키 61개 베이크), golem attack 1.0, skeleton attack 1.25, succubus attack 1.0 |

- 모든 몹: 같은 `animations` 키 세트(`act, attack, idle, move, rpg_hpbar, skill, walk`; 3종은 `sparkle` 추가). geometry는 몹마다 따로지만 뼈 이름은 리그 규격(arm_r, leg_fl, claw_l, seg_1~5, body…)을 따른다. biped idle이 `wing_l/wing_r`, walk가 `tail`을 움직이는데 없는 몹에서는 무시된다.
- 컨트롤러(`rp/animation_controllers/mob_biped.animation_controllers.json` 등): `move`(idle↔walk, `q.modified_move_speed > 0.05`, blend 0.2) + `act`(none → `skill: q.property('rpg:sk')`, `attack: q.property('rpg:atk')`; 복귀 `q.all_animations_finished && !q.property(...)`, blend 0.1). **death·hurt 상태 없음.**
- BP(예: `bp/entities/m_goblin_grunt.json`): `rpg:atk` bool, `rpg:sk` bool(둘 다 client_sync), `rpg:mood`, `rpg:hpshow`. 레벨별 체력 이벤트 `rpg:hp_50~300`. 충돌 0.51×0.87 등. 날개 몹은 `can_fly` + `navigation.hover`.

#### 4.2 클립 내용

| 리그 | attack (예비 → 타격) | skill | 걷기 |
|---|---|---|---|
| biped | arm_r −130° @0.18s(3.6t) → +25° @0.32s(6.4t), body y ±20° | 두 팔 −160° 들기 0.3~0.8s | 다리 ±32°, `q.anim_time*360` (1 보폭/초) |
| quad | head −25° @3t → +25°, 앞으로 2px @6t | 앞다리 들고 일어서기 0.35~0.7s | `q.anim_time*360*1.3` |
| flyer | body +40° 숙이며 4px 하강 @4t | 날개 펼치기 | body +8px 떠 있기, 날개 ±50° |
| spider | 집게 y ±35° @3t → 반대, 꼬리 −20° → +40° @6t | 일어서며 꼬리 찌르기 | 다리 y ±18°, `*360*1.6` |
| serpent | head −30° @3t → +20°, 앞으로 4px | seg_5 −40° 들기 | 마디 사인 파동 |
| slime | 찌그러짐 1.25 @3t → 늘어남 + 3px 점프 @6t | 720° 회전 + 1.3배 | 통통 튀기(`*300`) |
| wisp | scale 1.4 @4t | 1080° 회전 + 1.8배 | 회전 |

#### 4.3 문제

1. **예비 없음 — 평타 클립이 맞은 *뒤*에 나온다.** `mobs.js:143-147`: `world.afterEvents.entityHitEntity`에서 `rpg:atk = true`, 10틱 뒤 false. 바닐라 `melee_attack`이 이미 피해를 준 다음이라 몸짓은 결과 표시일 뿐이다. 클립 자체도 예비 3~4틱.
2. **외부 리그는 클립이 플래그보다 길다**: s_troll attack 40t, s_skeleton 25t, s_golem/s_succubus 20t vs `rpg:atk` 10t. 복귀 조건이 `all_animations_finished`라 끝까지 재생은 되지만 다음 타가 10~30t 안에 오면 재시작이 안 된다.
3. **스킬**: `casting(e, ticks)`(mobs.js:170)가 스킬이 돌려준 틱(예: charge 22t) 동안 `rpg:sk`를 켠다. 클립은 1.0s(20t) 고정이라 대부분 길이는 맞지만, 예비(텔레그래프 teleLine 14t)와 몸짓(0.3s에 자세 완성)이 따로 논다.
4. **발 미끄러짐**: 모든 리그 걷기가 `q.anim_time` 고정 주기. 이동 속도 0.22~0.34 + 신속 효과 + RP scale 0.6~1.7 차이를 반영하지 않는다. 던전 보스 walk도 같다(`q.anim_time*300`). 반례 `baekho.animation.json:140`은 `q.modified_distance_moved` 사용.
5. **피격 반응 없음**: hurt 클립·`q.hurt_time` 사용 없음(허수아비만 있음). 바닐라 붉은 깜빡임만.
6. **사망 클립 없음**(몹): 바닐라 기본 쓰러짐만. 던전 보스는 `move` 컨트롤러 `dead` 상태가 있다.
7. flyer/wisp는 몸 높이를 애니메이션 position(+8px / +4px)으로 띄운다 → 실제 히트박스는 바닥에 있고 몸은 떠 보인다(판정 위치 어긋남).

---

### 5. 기술별 클립을 넣는 방법 (원본 파일 수정 없이)

#### 5.1 Bedrock 제약 정리

| 항목 | 제약 | 영향 |
|---|---|---|
| 엔티티 정의 | BP `minecraft:entity`, RP `minecraft:client_entity` 모두 **identifier당 1개**. 여러 팩에 있으면 스택 위쪽 팩의 파일이 *통째로* 이긴다(병합 없음) | 새 속성·새 컨트롤러를 붙이려면 `rpg:db_xxx`의 BP/RP 엔티티를 add 팩에 **전체 사본**으로 둬야 한다. animation / controller 파일은 새 ID라 add 팩에 자유롭게 추가 가능 |
| 속성 개수 | 엔티티당 최대 32개 | 던전 보스는 4개 사용 → 여유 충분 |
| enum 값 | 값 최대 16개, 값 이름 32자 이내(영숫자·_) — 공식 문서 기준, 실기 확인 필요 | 기술마다 enum 값을 주는 방식(월드 보스 방식)은 기술 14~28개 보스에서 **한도 초과** → 기술 번호는 int 속성으로 |
| client_sync | 서버가 바꾼 값이 다음 틱 패킷으로 감. 같은 틱 안의 여러 변경은 마지막 값만 | 같은 클립 재시작은 "다른 값 1틱"에 기대지 말고 카운터 속성으로 |
| 컨트롤러 | 엔티티당 여러 개 병렬(`scripts.animate` 목록), 목록 항목에 조건식 가능(`{"amb": "q.property(...) == 'idle'"}`) | 기술 중 amb·idle 층 끄기 가능 |
| 재생 속도 | 컨트롤러 상태에는 속도 설정이 없음. 애니메이션 정의의 `anim_time_update`(Molang)로만 | 늘이기·줄이기 재사용은 **새 애니메이션 정의**가 필요(키 복사는 생성 스크립트로) |
| 자세 유지 | `"loop": "hold_on_last_frame"` | `_wu` 클립을 "끝 자세 유지"로 만들면 서버가 유지 길이를 정할 수 있음(4.0.3 규칙 그대로) |
| 클라 전용 쿼리 | `q.hurt_time`, `q.modified_distance_moved`, `q.modified_move_speed`, `q.is_alive`, `q.any_animation_finished` | 멈칫·발 맞춤은 BP 수정 없이 가능 |

#### 5.2 권장 구조

**(1) 팩 구성 — 빌드 생성 덮어쓰기**

- `arcania/add/rp/`를 새로 만들고(지금 add에는 `bp/scripts`만 있음) 빌드(`tools/build_arcania.py`)가 대상 보스마다
  - `add/bp/entities/db_xxx.json` = 원본 `bp/entities/db_xxx.json` + 속성 패치,
  - `add/rp/entity/db_xxx.entity.json` = 원본 클라 엔티티 + animations/animate 패치
  를 **생성**한다(손으로 복사하지 않음 → 원본이 바뀌어도 다시 생성). 새 클립·컨트롤러는 `add/rp/animations/b2_db_xxx.animation.json`, `add/rp/animation_controllers/b2_db_xxx.animation_controllers.json`.
- 팩 순서: add BP/RP가 원본보다 위에 있어야 한다(.mcaddon 묶음 매니페스트 확인).

**(2) 속성 (BP 패치)**

```jsonc
"rpg:attack_state": { "type": "enum", "client_sync": true, "default": "idle",
  "values": ["idle","strike","cast","slam","roar","enrage",          // 원본 6 — bosses.js·옛 표 보스·enrage 경로가 계속 씀
             "wu","act","rec","move","groggy","flinch","phase","ult"] },   // 14개 (≤16)
"rpg:move":  { "type": "int", "range": [0, 31], "default": 0, "client_sync": true },  // 기술 번호(보스별 표)
"rpg:seq":   { "type": "int", "range": [0, 3],  "default": 0, "client_sync": true },  // 기술 시작마다 +1 (같은 기술 재시작)
"rpg:phase": { "type": "int", "range": [0, 2],  "default": 0, "client_sync": true }   // 4.0.3: 0/1/2
```

- `rpg:phase` 범위를 0~2로 넓혀도 원본 렌더 컨트롤러 `== 1` 조건은 깨지지 않는다(3페이즈 장식이 필요하면 렌더 컨트롤러도 add에서 새 ID로).
- 4.0.3의 `grab`은 enum 대신 `rpg:move`의 기술 번호(grab_wu/hold/end)로 처리하면 한도 여유가 남는다.

**(3) 컨트롤러 (RP, 보스당 1개, 생성)**

`animate: ["move_b2", "body_b2", {"amb": "q.property('rpg:attack_state') == 'idle'"}, "rpg_hpbar"]` — 원본 `act`는 목록에서 빼고(파일은 그대로), `move`는 걷기 발 맞춤 버전으로 교체.

```
body_b2  initial idle
  idle    []                        → wu_a/wu_b: state=='wu' && seq%2==0/1 ; act_a/act_b: state=='act' && … ;
                                       groggy ; flinch ; phase ; ult ; 원본 strike/cast/slam/roar/enrage(옛 경로 유지)
  wu_a    [{ "w_0": "q.property('rpg:move')==0" }, { "w_1": "…==1" }, …]   blend 0.1, 클립은 hold_on_last_frame
  wu_b    (같은 목록)               ← seq 짝/홀로 번갈아 들어가 같은 기술도 재시작
  act_a / act_b  [{ "a_0": "…==0" }, …]   blend 0.04~0.08 (prism_dragon slam_hit 0.04와 같은 값)
  rec     act 클립이 회수까지 포함하면 생략 가능, 아니면 [{ "r_n": … }]
  groggy  [groggy(loop)] → getup 클립 상태 → idle
  flinch  [flinch] (8t)  → idle: q.any_animation_finished
  phase   [enrage] (원본 클립 재사용)
```

- 한 상태 안에 "가중치 조건식이 붙은 클립 목록"을 두면 기술 수가 늘어도 상태는 7~9개로 끝난다(상태를 기술마다 만들면 전이 식이 N² 로 늘어남: baekho_boss 9상태 컨트롤러가 이미 상태당 8개 전이).
- 엔진 쪽 변경(boss2.js): `startMove`에서 `rpg:move = m.clip`, `rpg:seq = (seq+1)&3`, 예비 시작 시점(`wu − lead` 대신 **0틱**)에 `wu`; 판정 `act`; 회수 `rec`; `endMove` → `idle`. `groggy()` → `groggy`, `flinch()` → `flinch`, `phaseTurn()` → `phase` + `rpg:phase = to−1`. 클립이 없는 기술(`m.clip` 없음)은 지금처럼 원본 상태 이름으로 돌아가게 하면 보스 하나씩 옮길 수 있다.

**(4) 클립 없이 당장 할 수 있는 것 — 템플릿별 lead 표 (엔진만 수정)**

`lead = m.lead ?? LEAD[템플릿][anim]` 로 바꾸면 3.2의 늦음 대부분이 사라진다.

| 템플릿 | strike | slam | cast | roar |
|---|---|---|---|---|
| A 인간형 | 9 | **14** | 8 | 8 |
| B 네발 | 8 | **17** | 12 | 12 |
| C 집게 | 9 (꼬리) / 8 (집게) | **20** | 12 | 12 |
| F 젤리 | 9 | 15 | 22 | 22 |
| G 버섯 | 15 | 25 | 12 | 12 |

- wu < lead이면 `min(wu, lead)`로 잘리므로 wu 2인 HOLD/BITE/STUCK/SINK 같은 반응기는 여전히 어긋난다 → 이런 건 `anim: "idle"` 또는 반응 전용 클립이 나올 때까지 그대로 두는 편이 낫다.
- chain + `wu ≤ lead` 기술의 재시작 문제는 `later(Math.max(2, wu − lead))`로 최소 2틱 idle을 보장하면 줄어든다(근본 해결은 `rpg:seq`).
- 이것만으로는 "예비 중 idle로 서 있는" 문제(idle 예비 6~48틱)는 그대로다.

**(5) 기존 클립에서 뽑아 쓸 수 있는 것 (생성 스크립트로 분할·재시간·좌우 반전)**

분할 = 키프레임을 예비 정점에서 잘라 `_wu`(0→정점, hold_on_last_frame) / `_act`(정점→끝, 시각을 0부터로 당김). 반전 = arm_l↔arm_r, fore_l↔fore_r 등 이름 교환 + 회전 y·z 부호 반전.

| 원본 클립 | 뽑을 클립 | 쓸 곳 |
|---|---|---|
| A strike (0.25s 분할) | `swing_wu`(팔 −150° 유지) / `swing_act` 7t | wolf P1a/P1b, old_mine P2a/b, nether P1, ruined P1, orc P2. 반전 → goblin 왼손 단검, ruined BACK/BSW(역방향), orc P2 둘째 타 |
| A slam (0.45s 분할) | `overhead_wu`(두 팔 −175°) / `overhead_act` 19t | old_mine P1, ruined P4, orc hammer/S4, goblin S2 |
| A cast | `raise_wu` 8t + 유지 | 소환·투척 예비(wolf S1, goblin S1/S3, old_mine S2, nether S1/S3/S4) |
| A roar | `ult_wu` 그대로 (4.0.3: roar → 궁극 예비) | 모든 U |
| A enrage | `phase` 그대로 | 페이즈 전환 |
| A death (0.6s 키 −20°/z 8°) | `groggy` 루프의 기준 자세, 역재생 → `getup` | 인간형 6종 공통 |
| 월드 `dokkaebi`/`goblin_king` club_slam, `fallen_knight` overhead·sweep·lunge·parry | 뼈 이름을 A 리그로 바꿔 이식(arm_r/forearm_r/hand_r → arm_r/fore_r) | 인간형 강공격·찌르기·가드. 키 5개에 예비 유지 구간이 있음 |
| 몹 `mob_biped.attack` | strike와 같은 축, 더 빠름(0.55s) | 연계 빠른 타(P1c, P2b) |
| B strike | `bite_wu`(머리 −25°·턱 35°) / `bite_act` | out_snow P2/BITE, wolf P3 물기(턱 뼈가 있으니 A 리그에도 jaw 키만 이식) |
| B slam 0~8t | `rear_wu`(일어서기 −35°) — 내려찍기 act는 **새로 제작**(−35° → +15°, 앞다리 내림) | out_snow P3·S1 |
| C strike | 꼬리 키만 → `sting_wu/act`, 집게 키만 → `pinch_wu/act` | out_desert P3 / P2 (한 클립을 둘로 나누면 "집게냐 꼬리냐"가 읽힘) |
| C slam | `stomp` 재시간(20t → 10t) | out_desert P5 |
| F slam | `squash_wu`(찌그러짐 유지) / `hop_act`(점프 높이 6px → 24px로 키움) | meadow P4·H·S2 |
| G strike | 팔 들기 5t + 내리기 3t로 재시간 | shroom P1/CAPE |
| `prism_dragon` windup/hit/recover | 구조만 본뜸 | 모든 보스의 강공격 |

재시간은 `anim_time_update: "q.anim_time + q.delta_time * k"`를 넣은 새 정의로 하면 키를 다시 찍지 않아도 된다.

**(6) 공통 클립 (몸 리그별, 같은 리그 보스가 공유 — 4.0.3 허용 범위)**

`flinch`(8t, `q.hurt_time` 또는 `flinch` 상태), `groggy`(루프), `getup`(14t), `turn`(뒤돌기), 이동기 1개(`skid`/`leap`/`stalk`). 인간형 6종이 공유하면 6클립 × 1회 제작.

#### 5.3 보스별 작업량 추정

가정: 생성 클립(분할·재시간·반전·이식) 0.1h/개(스크립트 작성 후), 새 키프레임 클립 0.5h(뼈 10~20개 리그, 키 4~8개) ~ 1h(무기·소품 포함), 컨트롤러·속성은 생성이라 보스당 0.5h(표 작성 + 실기 확인). 클립 수는 4.0.3 예산(교본 14~16, Lv37 18~22, Lv40+ 24~28).

| 보스 | 기술(이름 기준) | 목표 클립 | 원본에서 뽑기 | 새로 제작 | 추정 |
|---|---|---|---|---|---|
| db_meadow | 7 + 이동 H | 15 | 5 (squash/hop/phase/ult/death→groggy) | 10 (왕홀 톡톡 wu/act — scepter 뼈 직접 회전, 파동, 방울 뱉기, 분열, 굴러가기) | 6~7h |
| db_shroom_cave | 9 | 16 | 5 | 11 (지팡이 휘두르기·찍기, 들숨/기침 루프, 갓 숙이기) | 7~8h |
| db_wolf_valley | 10 | 20 | 9 (swing×2, overhead, raise, ult, phase, 공통 3) | 11 (짓밟기 — 다리 키, 물기 jaw, 어깨 들이받기, 바위 줍기/던지기, 재생 웅크림, 사레) | 8~9h |
| db_old_mine | 10 | 20 | 9 | 11 (광차 돌진 자세, 화로 분출, 증기/화로문, 과열 루프) | 8~9h |
| db_goblin_cave | 10 + 이동 4 | 22 | 8 (swing 반전 → 쌍단검 연타 3타) | 14 (회전, 미끄러져 찌르기, 공중제비, 옆걸음, 금화 세기, 보물 줍기) | 10~11h |
| db_x_nether_39 | 10 + 이동 3 | 20 | 9 | 11 (화로 흔들기 — brazier 뼈, 잿불 쓸기 치마 판정, 화로 되살리기) | 8~9h |
| db_orc_outpost | 10 (×3페이즈 박자) | 22 | 9 | 13 (북 치기 drum, 망치 2연, 어깨 걸이 grab 3개, 멧돼지 돌격, 박자 걸음) | 10~11h |
| db_ruined_village | 10 + 이동 2 | 20 | 9 (낫 = swing, 올려베기 = 반전·역재생) | 11 (끌어당기기, 바꿔치기, 까마귀 떼, 흔들흔들 루프) | 8~9h |
| db_out_desert | 6 + 이동 | 18 | 7 (sting/pinch 분할, stomp 재시간) | 11 (잡기 grab_wu/hold/end, 꼬리 박힘 루프, 옆걸음 — 다리 8개 키) | 9~10h |
| db_out_snow | 9 + 이동 3 | 20 | 6 (bite 분할, rear_wu, roar) | 14 (내려찍기 act, 물고 흔들기 루프, 뒷발 차기, 덮치기, 허우적 루프, 질주·맴돌기 — 네발 보행 키) | 10~12h |

합계 약 85~95시간(공통 인간형 클립 공유 시 −6h). 리그 공통 클립을 먼저 만들고(인간형 6종이 이득을 가장 크게 봄), 늦음이 가장 큰 순서(shroom_cave → out_desert → out_snow → meadow → 인간형 slam)로 진행하는 것을 권한다.

#### 5.4 몹 개선 (같은 방식, 리그 7개만 고치면 178종에 적용)

1. 평타 예비: `mobs.js`의 `entityHitEntity` 후처리 대신, 몹 근접을 `melee_attack`의 `attack_once`/`delayed_attack` 계열로 바꾸거나 스크립트가 공격 전에 `rpg:atk`를 켜고 n틱 뒤 판정. 클라는 기존 `attack` 클립을 `attack_wu`(정점 유지) / `attack_act`로 분할(리그당 2클립, 생성).
2. 걷기 발 맞춤: 새 정의 `walk_b2`에 `anim_time_update: "q.anim_time + q.delta_time * q.modified_move_speed * K"`(리그별 K 하나) 또는 `q.modified_distance_moved` 기반 식 — 7개 리그 × 1클립.
3. 피격: 리그당 `hurt` 1클립(6~8t), 컨트롤러 조건 `q.hurt_time > 0`(training_dummy 방식) — **BP 수정 불필요**.
4. 사망: 리그당 `death`(hold_on_last_frame) + `!q.is_alive` 상태.
5. 몹도 클라 엔티티가 identifier마다 있어 181개 RP 엔티티를 add 팩에서 생성 덮어쓰기 해야 한다(내용은 animations 맵 3~4줄 추가뿐 → 생성 스크립트로 충분). BP 수정은 1번(공격 예비)에만 필요.

#### 5.5 위험 · 확인할 것

- enum 16개 한도·property 개수 한도는 실기(현재 대상 버전)에서 한 번 확인할 것. 14개 안으로 설계해 두었다.
- 덮어쓴 BP 엔티티가 원본보다 위에 로드되는지(팩 순서) — 틀리면 속성이 없어 `setProperty`가 조용히 실패한다(boss2.js는 모두 try/catch라 에러도 안 보인다). 엔진에 "속성 존재 확인 → 없으면 옛 6상태로" 분기를 두면 안전하다.
- `move`(걷기)와 몸 컨트롤러가 같은 뼈를 더하는 구조는 유지된다 → 기술 중 lock(movement 0)으로 walk가 꺼지지만, 엔진이 teleport/lerp로 옮기는 기술은 walk가 켜진다. 이동기 상태에서는 `move_b2`를 idle로 고정하는 조건(`q.property('rpg:attack_state') == 'idle'`)을 넣을 것.
- 판정 캡슐 표(4.0.3 "빌드 때 클립에서 뽑은 부위 위치")는 새 클립에서만 의미가 있다. 원본 클립은 무기 뼈를 직접 안 움직이고 RP scale(1.13~1.7)과 BP 충돌 상자가 따로라, 원본 클립 기준 위치 표는 만들지 말 것.


---


## D. 생물 파티클 (용 · 주작 · 사신수 · 흉수 · 렉스)

방법: 원본 스크립트의 스킬 함수를 가짜 서버(`tools/sim/fx/`)에서 그대로 돌려 `spawnParticle` 호출을 모두 기록하고, RP 파티클 JSON의 molang 식(위치 · 방향 · 속도 · 파라메트릭 이동 · 색 · UV)을 계산해 점을 찍어 그렸다. 그림 텍스처는 해당 칸의 실제 색으로 칠했다. 게임 화면이 아니라 계산한 점 구름이다.

![생물 파티클](img/arcania_creatures.png)

### D.1 무엇을 어떻게 그리나

| 생물 | 스킬 (파일) | 그리는 방식 | 파티클 |
|---|---|---|---|
| 청룡 | ③ 청룡 강림 `dragon` (cheongryong.js) | `drawDragon`: 곡선 경로를 따라 몸통 고리 5개(각 46점) · 톱니 등가시 · 흰 갈기 12줄 · 네 다리와 발톱 3개 · 물결 수염 2가닥 · 꼬리 지느러미 · 머리 윤곽(26마디 꺾은선을 좌우 대칭으로 300점) + 채움(폭 안쪽을 채운 300점) · 빛나는 눈. 매 틱 머리 위치를 옮기고, 몸통은 1.7초 남아 꼬리가 된다 | `cr_body` `cr_head` `cr_headfill` `cr_line` `cr_glow` |
| 청룡 (거대) | ④ 천룡추 `dragonDive` | 머리는 손그림 텍스처 `rpg_cr_dragonhead`(1920×968, 8px 칸 240×121)를 한 평면 위에 찍는다. 몸은 그 그림의 목 토막(`cr_bigbody`)을 체인 25마디로 이어 S자로 물결치게 한다. 플레이어 옆에서 나란히 날다가 함께 내리꽂는다 | `cr_bighead` 3,800점/틱 · `cr_bigbody` 마디당 20~115점 |
| 흑룡 | ② 흑룡 비행 · ③ 천쇄 동행 · ④ 용린옥 (heukryong.js `Drake`) | 청룡의 `drawDragon`을 그대로 쓰고 색만 흑요석 보라(`hrd_*`, recolor_dragon.py)로 바꿨다. 지나온 자리 42개를 기억해 몸이 그 길을 따라 3D로 굽이친다. 등 날개는 `hr_wing`(파라메트릭으로 퍼덕임) | `hrd_body/head/headfill/line/glow`, `hr_wing` |
| 주작 | ③ 비상 `soar` · ② 연사 · 1~3단 (jujak.js) | 불새 몸은 `jj_feather` 깃털(반원 휘어짐) 수십 장을 날개 모양으로 펼쳐 만든다. 활 · 큰 불화살은 손그림 텍스처(`rpg_jj_bow` 72×73칸, `rpg_jj_bigarrow` 120×29칸)를 찍는다 | `jj_feather` `jj_bow` `jj_bigarrow` `jj_trail` |
| 백호 | ④ 천붕 `apex` (baekho.js) | 타원체 덩어리(`bh_blob`) 12개 남짓으로 머리 · 몸 · 앞발을 만들고 할퀴기 자국(`bh_claw`, `bh_line`)을 붙인다. 끝에 하늘에서 박히는 "연기 도끼"는 손그림 텍스처 `rpg_bh_art`(1200×1272) | `bh_blob` `bh_claw` `bh_art` `bh_art_solid` |
| 현무 | ④ 천수진 `descent` · ② 독굴진 (hyeonmu.js) | 등껍질 돔(`hm_dome`, 육각 `hm_scale`) + 가시 + 뱀(`serpent`: 비늘 점을 경로에 뿌림). 방패는 텍스처 `rpg_hm_shield` | `hm_scale` `hm_shield` `hm_spike` `hm_dome` |
| 궁기 | ② 활공 · ④ (fiends.js) | 등에 붉은 날개 깃 7갈래를 파라메트릭으로 퍼덕인다(70점 × 2) | `qq_wing` `qq_claw` |
| 도철 | ④ (fiends.js) | 도철 가면 그림(`rpg_tt_mask`, 48×32)을 크게 띄우고 아래에서 아가리가 닫힌다(`tt_jaw`, 파라메트릭) | `tt_mask` `tt_jaw` `tt_vortex` |
| 렉스 생물 | 바다뱀의 노래 `tri3` · 레비아탄 `lv3` · 서리 용 `ic3` · 용 해골 `bal3` (rex_skills.js) | `creature()`: 관(`rx_tube`) 마디 + 상자 머리(`rx_box`). 길이 4~8m, 수백 점의 작은 저해상도 생물 | `rx_tube` `rx_box` |

쓰이지 않는 것: `rpg_hr_dragon`(파라메트릭 용 몸 한 줄)은 어떤 스크립트도 부르지 않는다.

### D.2 비용 (스킬 1회, 오프라인 모의)

| 스킬 | 총 입자 | 동시 최대(수명 반영) | 예산(`pbudget`) |
|---|---|---|---|
| 청룡 ④ 천룡추 | 47.0만 | **8.3만** | 안 거침 |
| 청룡 ③ 강림 | 23.3만 | 2.2만 | 안 거침 |
| 현무 ④ 천수진 | 23.1만 | 2.1만 | 안 거침 |
| 주작 ③ 비상 / ② 연사 | 8.2만 / 8.0만 | 2.1만 / 2.0만 | 안 거침 |
| 백호 ④ 천붕 | 15.8만 | 1.9만 | 안 거침 |
| 흑룡 ② 비행 / ③ 천쇄 / ④ 용린옥 | 13.0만 / 24.8만 / 23.5만 | 1.1만 / 0.9만 / 1.3만 | 거침(이미 깎인 값) |
| 궁기 · 도철 · 렉스 생물 | 0.2만~0.6만 | 0.2만 이하 | 렉스 · 흉수는 거침 |

`pbudget`의 장식 한도는 4.5만(휴대폰 기준)이다. 천룡추 하나가 그 두 배에 가깝고, 사신수 무기 4종(청룡 · 주작 · 백호 · 현무)은 `spend()`를 아예 부르지 않아 여러 명이 동시에 쓰면 한도를 넘는다.

### D.3 문제와 고칠 점

1. **그림 텍스처 낭비**: 그림 방식은 격자 칸을 무작위로 고르는데, 그림 칸 중 불투명한 것은 용 머리 28%, 활 23%, 화살 20%뿐이다. 나머지 점은 투명 칸에 떨어져 보이지 않지만 생성 · 갱신 비용은 그대로 든다.
   - 천룡추 머리 3,800점/틱 중 약 2,700점이 버려진다.
   - 활은 `filled/fill`로 보정해 4,700~5,300점을 뿌리고 약 1,400점만 보인다.
   - 고칠 방법: 빌드 때 불투명 칸만 빽빽하게 모은 아틀라스와 칸 번호 → 그림 좌표 표를 만들어 molang이 불투명 칸만 고르게 한다. 같은 모양에 입자는 약 1/4이 된다.
2. **연사 중 활이 성김**: `jujak.js:567`만 `n: 1400`으로 고정이다. 다른 곳처럼 보정하지 않아 보이는 점이 약 330개뿐이고 활이 듬성듬성 보인다.
3. **사신수 무기 예산 누락**: 4개 파일의 `pt()`에 `spend()`를 넣는다(흑룡 파일과 같은 방식). 판정용은 prio 0으로 둔다.
4. **천룡추 몸 마디 수명**: `cr_bigbody`가 `life × 3`(0.6초)으로 남아 마디가 3겹으로 겹친다. 동시 입자 8.3만 중 큰 몫이다. 1.5배로 줄여도 꼬리 잔상은 남는다.
5. **백호 실루엣**: 타원 덩어리를 뭉친 방식이라 어느 각도에서 봐도 호랑이로 잘 읽히지 않는다(갤러리 가운데). 머리 · 귀 · 줄무늬 같은 특징 선을 `cr_line`처럼 덧그리는 편이 낫다.

재현: `tools/sim/fx/setup.sh <dir> <Arcania BP scripts>` → `node probe.mjs cheongryong.js dragonDive 200` → `RP=<Arcania RP> node evalpts.mjs dragonDive 110` → `python3 render.py a.png 900 600 90 0 cr_big out/dragonDive_110.pts.json`.

### D.4 반영 (v6.5)

- 주작의 활 `rpg:jujak_bow`를 Bladework 주작 무기(`ember`)에 연결했다(청룡의 창 → `azure`와 같은 방식, `BP/scripts/rpg.js`).
  - 쉬프트 두 번: 주작 고유기. 10초 동안 점프할 때마다 불꽃 잔상(3D `bw:jujak_ghost`)이 남고 적의 등 뒤로 순간이동한다.
  - 마지막에 3D 불의 고리 `bw:jujak_ring`이 적을 세 바퀴 휘감고 구로 뭉쳤다가 터진다.
  - 평타는 주작 단검 콤보(불씨 심기 · 등 뒤 점화)다. 피해 단위는 Arcania 공격력(ATK 240)이다.
- 원본 Arcania 주작 스킬(파티클 불새)은 통합 빌드에서 원래 꺼져 있어(`castKey`) 바뀌지 않았다.
- 오프라인 검사: `tools/sim/p5_jujak_bow.mjs`.
