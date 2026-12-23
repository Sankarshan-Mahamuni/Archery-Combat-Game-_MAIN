const ELEM_COLORS = {
  Fire: "#f55f4b", Ice: "#82d7ff", Water: "#41a5fa", Electric: "#ffe050",
  Air: "#afe6f5", Earth: "#b68c58", Toxin: "#87dc5a", Dark: "#a569d7",
  Light: "#fff5a5", Chaos: "#ff5fc3", Spirit: "#7dfacd", Metal: "#b9cade",
};

const ELEM_LORE = {
  Fire: "Forged in volcanic calderas, igniting shields and melting frost.",
  Ice: "Carved from eternal glaciers, freezing momentum on impact.",
  Water: "Drawn from abyssal tides, extinguishing flames and eroding stone.",
  Electric: "Infused with tempest lightning, arcing violently through metal and water.",
  Air: "Tempered in high-altitude gales for swift, piercing trajectories.",
  Earth: "Weighted with tectonic ore to shatter wind barriers and ground storms.",
  Toxin: "Coated in alchemical venom that corrupts light and weakens armor.",
  Dark: "Woven from shadow-iron, devouring radiance on contact.",
  Light: "Blessed in solar shrines to banish darkness and purify corruption.",
  Chaos: "Unstable arcane plasma that amplifies destructive resonance.",
  Spirit: "Ethereal shafts that phase cleanly past mundane steel.",
  Metal: "Precision-forged alloy tips built for raw kinetic impact.",
};

const state = {
  config: null,
  difficulty: "medium",
  botName: "Commander Arjun",
  playerDeck: [],
  aiDeck: [],
  selected: [],
  playerHp: 200,
  aiHp: 200,
  round: 1,
  maxRounds: 5,
  phase: "player_pick",
  lastRound: null,
  codexFilter: "ALL",
  codexSelected: "Fire Spark",
  bgmOn: false,
  logText: "Select 3 arrows from your quiver and commit to battle!",
};

function arrowSvg(elem, size = 44) {
  const col = ELEM_COLORS[elem] || "#ffd166";
  return `
    <svg width="${size}" height="${size * 0.72}" viewBox="0 0 80 56" style="filter:drop-shadow(0 0 6px ${col})">
      <line x1="10" y1="46" x2="64" y2="12" stroke="${col}" stroke-width="4" stroke-linecap="round"/>
      <polygon points="72,7 54,11 63,24" fill="#ffffff" stroke="${col}" stroke-width="1.2"/>
      <polygon points="10,46 4,38 14,39" fill="${col}" opacity="0.85"/>
      <polygon points="10,46 18,52 17,42" fill="${col}" opacity="0.85"/>
      <circle cx="40" cy="27" r="4" fill="#fff" opacity="0.5"/>
    </svg>`;
}

function loadProfile() {
  const def = {
    xp: 0, wins: 0, losses: 0, draws: 0, bestPower: 0,
    elements: {}, arrowCounts: {},
    bots: { easy: { w: 0, l: 0, d: 0 }, medium: { w: 0, l: 0, d: 0 }, hard: { w: 0, l: 0, d: 0 } },
    history: [],
  };
  try {
    return { ...def, ...JSON.parse(localStorage.getItem("archery_profile_v1") || "{}") };
  } catch { return def; }
}

function saveProfile(p) {
  localStorage.setItem("archery_profile_v1", JSON.stringify(p));
}

let profile = loadProfile();

// Ambient floating embers on arena canvas
function startAmbientEmbers() {
  const canvas = document.getElementById("fx-canvas");
  const embers = Array.from({ length: 28 }, () => ({
    x: Math.random(), y: Math.random(),
    vy: 0.0008 + Math.random() * 0.0014,
    vx: (Math.random() - 0.5) * 0.0006,
    r: 1.2 + Math.random() * 2.2,
    a: 0.3 + Math.random() * 0.55,
  }));

  function tick() {
    if (state.phase !== "animating") {
      if (canvas.width !== canvas.offsetWidth || canvas.height !== canvas.offsetHeight) {
        canvas.width = canvas.offsetWidth;
        canvas.height = canvas.offsetHeight;
      }
      const ctx = canvas.getContext("2d");
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      embers.forEach(e => {
        e.y -= e.vy; e.x += e.vx;
        if (e.y < 0) { e.y = 1.02; e.x = Math.random(); }
        ctx.fillStyle = `rgba(255, 195, 95, ${e.a})`;
        ctx.beginPath();
        ctx.arc(e.x * canvas.width, e.y * canvas.height, e.r, 0, Math.PI * 2);
        ctx.fill();
      });
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

async function init() {
  const res = await fetch("/api/config");
  state.config = await res.json();
  state.weaponMap = Object.fromEntries(state.config.weapons.map(w => [w.name, w]));
  setupTabs();
  setupControls();
  renderRulesGuide();
  renderCodex();
  renderProfile();
  startAmbientEmbers();
  await startNewMatch();
}

function setupTabs() {
  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-view").forEach(v => v.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
      if (btn.dataset.tab === "profile") renderProfile();
    });
  });
}

function setupControls() {
  document.querySelectorAll(".diff-btn").forEach(btn => {
    btn.addEventListener("click", async () => {
      document.querySelectorAll(".diff-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      state.difficulty = btn.dataset.diff;
      await startNewMatch();
    });
  });

  document.getElementById("reset-btn").addEventListener("click", startNewMatch);
  document.getElementById("play-again-btn").addEventListener("click", () => {
    document.getElementById("gameover-modal").classList.add("hidden");
    startNewMatch();
  });

  const bgmBtn = document.getElementById("bgm-toggle");
  const audio = document.getElementById("bgm-audio");
  audio.volume = 0.35;
  bgmBtn.addEventListener("click", () => {
    if (state.bgmOn) {
      audio.pause();
      state.bgmOn = false;
      bgmBtn.textContent = "BGM: OFF";
      bgmBtn.classList.remove("active");
    } else {
      audio.play().catch(() => {});
      state.bgmOn = true;
      bgmBtn.textContent = "BGM: ON";
      bgmBtn.classList.add("active");
    }
  });

  document.getElementById("commit-btn").addEventListener("click", handleCommitOrNext);
}

async function startNewMatch() {
  const res = await fetch("/api/new-match", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ difficulty: state.difficulty }),
  });
  const data = await res.json();
  state.botName = data.bot_name;
  state.playerDeck = data.player_deck;
  state.aiDeck = data.ai_deck;
  state.playerHp = data.player_hp;
  state.aiHp = data.ai_hp;
  state.round = 1;
  state.selected = [];
  state.phase = "player_pick";
  state.lastRound = null;
  state.logText = `New match vs ${state.botName} (${state.difficulty.toUpperCase()})`;
  renderArena();
}

function renderArena() {
  document.getElementById("round-indicator").textContent = `ROUND ${state.round}/${state.maxRounds}`;
  document.getElementById("battle-log-line").textContent = state.logText;
  document.getElementById("ai-panel-title").textContent = state.botName.toUpperCase();
  document.getElementById("player-hp-fill").style.width = `${(state.playerHp / 200) * 100}%`;
  document.getElementById("player-hp-text").textContent = `Player HP: ${Math.round(state.playerHp)}/200`;
  document.getElementById("ai-hp-fill").style.width = `${(state.aiHp / 200) * 100}%`;
  document.getElementById("ai-hp-text").textContent = `AI HP: ${Math.round(state.aiHp)}/200`;
  document.getElementById("player-deck-meta").textContent = `Select 3 arrows (${state.selected.length}/3)`;
  document.getElementById("ai-deck-meta").textContent = `${state.difficulty.toUpperCase()} AI (${state.aiDeck.length} arrows)`;

  const banner = document.getElementById("arena-banner");
  const slots = document.getElementById("quiver-slots");
  const bd = document.getElementById("round-breakdown");
  const commitBtn = document.getElementById("commit-btn");

  if (state.phase === "player_pick") {
    banner.textContent = "Select 3 arrows and commit to battle!";
    slots.classList.remove("hidden");
    bd.classList.add("hidden");
    slots.innerHTML = [0, 1, 2].map(i => {
      const name = state.selected[i];
      if (!name) return `<div class="slot-box">Slot ${i + 1}</div>`;
      const w = state.weaponMap[name];
      return `<div class="slot-box filled"><strong>${name.replace(" Arrow", "")}</strong><span>${w.Element} • ${w.Damage} DMG</span></div>`;
    }).join("");
    commitBtn.textContent = "COMMIT ROUND";
    commitBtn.disabled = state.selected.length !== 3;
  } else if (state.phase === "round_resolved" && state.lastRound) {
    const d = state.lastRound;
    banner.textContent = d.winner === "Player"
      ? `VICTORY! ${state.botName.toUpperCase()} TAKES ${Math.round(d.damage_to_ai)} DMG`
      : d.winner === "AI"
      ? `${state.botName.toUpperCase()} WINS! YOU TAKE ${Math.round(d.damage_to_player)} DMG`
      : "CLASH TIED — NO DAMAGE";
    slots.classList.add("hidden");
    bd.classList.remove("hidden");
    bd.innerHTML = `
      <div class="bd-card ${d.winner === "Player" ? "win" : "lose"}">
        <h4>YOUR COMBO</h4>
        <div>${d.player_combo.map(x => x.replace(" Arrow", "")).join(", ")}</div>
        <div>Base: ${d.player_base.toFixed(0)} | Syn: ${d.player_syn.toFixed(2)}x | Elem: ${d.player_elem_eff.toFixed(2)}x</div>
        <div class="bd-pwr">Power: ${d.player_power.toFixed(1)}${d.player_heal ? ` <span style="color:#48cf82;font-size:12px">(+${d.player_heal} HP)</span>` : ""}</div>
      </div>
      <div class="bd-card ${d.winner === "AI" ? "win" : "lose"}">
        <h4>${state.botName.toUpperCase()} COMBO</h4>
        <div>${d.ai_combo.map(x => x.replace(" Arrow", "")).join(", ")}</div>
        <div>Base: ${d.ai_base.toFixed(0)} | Syn: ${d.ai_syn.toFixed(2)}x | Elem: ${d.ai_elem_eff.toFixed(2)}x</div>
        <div class="bd-pwr">Power: ${d.ai_power.toFixed(1)}${d.ai_heal ? ` <span style="color:#48cf82;font-size:12px">(+${d.ai_heal} HP)</span>` : ""}</div>
      </div>`;
    commitBtn.textContent = "NEXT ROUND";
    commitBtn.disabled = false;
  }

  // Render Player Deck with glowing SVG Arrow Art
  const pGrid = document.getElementById("player-deck-grid");
  pGrid.innerHTML = state.playerDeck.map((name, idx) => {
    const w = state.weaponMap[name];
    const sel = state.selected.includes(name) ? "selected" : "";
    return `
      <div class="arrow-card ${sel}" data-name="${name}">
        <div class="card-title-row">${idx + 1}. ${name}</div>
        <div class="card-dmg">DMG: ${w.Damage}</div>
        <div class="card-art">${arrowSvg(w.Element, 50)}</div>
        <span class="elem-pill" style="background:${ELEM_COLORS[w.Element]}">${w.Element}</span>
      </div>`;
  }).join("");

  pGrid.querySelectorAll(".arrow-card").forEach(el => {
    el.addEventListener("click", () => {
      if (state.phase !== "player_pick") return;
      const name = el.dataset.name;
      if (state.selected.includes(name)) {
        state.selected = state.selected.filter(x => x !== name);
      } else if (state.selected.length < 3) {
        state.selected.push(name);
      }
      renderArena();
    });
  });

  // Render AI Deck
  const playedSet = new Set(state.phase === "round_resolved" && state.lastRound ? state.lastRound.ai_combo : []);
  document.getElementById("ai-deck-grid").innerHTML = state.aiDeck.map((name, idx) => {
    const w = state.weaponMap[name];
    return `
      <div class="arrow-card opponent ${playedSet.has(name) ? "played" : ""}">
        <div class="card-title-row">${idx + 1}. ${name}</div>
        <div class="card-dmg">DMG: ${w.Damage}</div>
        <div class="card-art">${arrowSvg(w.Element, 50)}</div>
        <span class="elem-pill" style="background:${ELEM_COLORS[w.Element]}">${w.Element}</span>
      </div>`;
  }).join("");
}

async function handleCommitOrNext() {
  if (state.phase === "player_pick" && state.selected.length === 3) {
    const btn = document.getElementById("commit-btn");
    btn.disabled = true;
    btn.textContent = "CLASHING...";

    const res = await fetch("/api/play-round", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        difficulty: state.difficulty,
        player_deck: state.playerDeck,
        ai_deck: state.aiDeck,
        player_choice: state.selected,
      }),
    });
    const details = await res.json();
    state.phase = "animating";
    await playVolleyAnimation(details);

    state.lastRound = details;
    if (details.winner === "Player") {
      state.aiHp = Math.max(0, state.aiHp - Math.round(details.damage_to_ai));
      state.logText = `Round ${state.round}: You dealt ${Math.round(details.damage_to_ai)} DMG to ${state.botName}!`;
    } else if (details.winner === "AI") {
      state.playerHp = Math.max(0, state.playerHp - Math.round(details.damage_to_player));
      state.logText = `Round ${state.round}: ${state.botName} dealt ${Math.round(details.damage_to_player)} DMG!`;
    } else {
      state.logText = `Round ${state.round}: Clash tied!`;
    }
    if (details.player_heal > 0) state.playerHp = Math.min(200, state.playerHp + details.player_heal);
    if (details.ai_heal > 0) state.aiHp = Math.min(200, state.aiHp + details.ai_heal);

    profile.bestPower = Math.max(profile.bestPower, details.player_power);
    details.player_combo.forEach(c => {
      const el = state.weaponMap[c].Element;
      profile.elements[el] = (profile.elements[el] || 0) + 1;
      profile.arrowCounts[c] = (profile.arrowCounts[c] || 0) + 1;
    });
    saveProfile(profile);

    state.playerDeck = state.playerDeck.filter(c => !details.player_combo.includes(c));
    state.aiDeck = state.aiDeck.filter(c => !details.ai_combo.includes(c));
    state.phase = "round_resolved";
    renderArena();
  } else if (state.phase === "round_resolved") {
    if (state.playerHp <= 0 || state.aiHp <= 0 || state.playerDeck.length < 3 || state.round >= state.maxRounds) {
      finishMatch();
    } else {
      state.round += 1;
      state.selected = [];
      state.phase = "player_pick";
      renderArena();
    }
  }
}

function finishMatch() {
  const res = state.playerHp > state.aiHp ? "VICTORY" : (state.aiHp > state.playerHp ? "DEFEAT" : "DRAW");
  if (res === "VICTORY") { profile.wins += 1; profile.bots[state.difficulty].w += 1; profile.xp += 300; }
  else if (res === "DEFEAT") { profile.losses += 1; profile.bots[state.difficulty].l += 1; profile.xp += 80; }
  else { profile.draws += 1; profile.bots[state.difficulty].d += 1; profile.xp += 150; }
  profile.history.unshift({
    bot: state.botName, diff: state.difficulty.toUpperCase(), result: res,
    score: `${Math.round(state.playerHp)} - ${Math.round(state.aiHp)}`,
    date: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
  });
  profile.history = profile.history.slice(0, 10);
  saveProfile(profile);

  document.getElementById("modal-title").textContent = `${res}!`;
  document.getElementById("modal-score").textContent = `You: ${Math.round(state.playerHp)} HP vs ${state.botName}: ${Math.round(state.aiHp)} HP`;
  document.getElementById("gameover-modal").classList.remove("hidden");
}

function playVolleyAnimation(details) {
  return new Promise(resolve => {
    const canvas = document.getElementById("fx-canvas");
    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight;
    const ctx = canvas.getContext("2d");
    const cx = canvas.width / 2, cy = canvas.height / 2;
    const start = performance.now();
    const duration = 1150;

    function frame(now) {
      const t = Math.min(1, (now - start) / duration);
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      details.player_combo.forEach((name, i) => {
        const col = ELEM_COLORS[state.weaponMap[name].Element];
        const x = 155 + (cx - 155) * t;
        const y = cy + (i - 1) * 18 - Math.sin(t * Math.PI) * 44;
        ctx.shadowColor = col; ctx.shadowBlur = 12;
        ctx.strokeStyle = col; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(x - 32, y); ctx.lineTo(x, y); ctx.stroke();
      });

      details.ai_combo.forEach((name, i) => {
        const col = ELEM_COLORS[state.weaponMap[name].Element];
        const x = (canvas.width - 155) - (cx - 155) * t;
        const y = cy + (i - 1) * 18 - Math.sin(t * Math.PI) * 44;
        ctx.shadowColor = col; ctx.shadowBlur = 12;
        ctx.strokeStyle = col; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(x + 32, y); ctx.lineTo(x, y); ctx.stroke();
      });

      ctx.shadowBlur = 0;
      if (t > 0.76) {
        const r = (t - 0.76) * 360;
        ctx.strokeStyle = `rgba(255, 217, 125, ${1 - (t - 0.76) / 0.24})`;
        ctx.lineWidth = 3.5;
        ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
      }

      if (t < 1) requestAnimationFrame(frame);
      else { ctx.clearRect(0, 0, canvas.width, canvas.height); resolve(); }
    }
    requestAnimationFrame(frame);
  });
}

function renderProfile() {
  const total = profile.wins + profile.losses + profile.draws;
  const wr = total ? Math.round((profile.wins / total) * 100) : 0;
  const lvl = Math.floor(profile.xp / 500) + 1;
  const lvlXp = profile.xp % 500;

  document.getElementById("hero-level-badge").textContent = `LVL ${lvl}`;
  document.getElementById("hero-rank").textContent = lvl >= 10 ? "GRANDMASTER ARCHER" : (lvl >= 4 ? "TACTICAL COMMANDER" : "INITIATE ARCHER");
  document.getElementById("xp-fill").style.width = `${(lvlXp / 500) * 100}%`;
  document.getElementById("xp-text").textContent = `XP: ${lvlXp} / 500`;

  const topArrows = Object.entries(profile.arrowCounts || {}).sort((a, b) => b[1] - a[1]).slice(0, 3).map(x => x[0]);
  const eq = topArrows.length ? topArrows : ["Light Radiant", "Electric Storm", "Light Holy"];
  document.getElementById("equipped-row").innerHTML = eq.map(name => {
    const w = state.weaponMap?.[name];
    return `<div class="eq-mini">${w ? arrowSvg(w.Element, 36) : ""}<div>${name.replace(" Arrow", "")}</div></div>`;
  }).join("");

  document.getElementById("win-rate-text").textContent = `${wr}%`;
  document.getElementById("win-gauge-circle").style.strokeDashoffset = 251.2 * (1 - wr / 100);
  document.getElementById("wld-text").textContent = `WINS: ${profile.wins} / LOSSES: ${profile.losses}`;
  document.getElementById("stat-matches").textContent = total;
  document.getElementById("stat-best-pwr").textContent = profile.bestPower.toFixed(1);
  const fav = Object.entries(profile.elements).sort((a, b) => b[1] - a[1])[0];
  document.getElementById("stat-fav-elem").textContent = fav ? fav[0] : "—";

  document.getElementById("bot-records").innerHTML = Object.entries(state.config.bots).map(([k, b]) => {
    const r = profile.bots[k] || { w: 0, l: 0, d: 0 };
    return `<div class="bot-rec-row"><span>${b.name} (${k.toUpperCase()})</span><span>${r.w}W - ${r.l}L - ${r.d}D</span></div>`;
  }).join("");

  document.getElementById("history-list").innerHTML = profile.history.length
    ? profile.history.map(h => `<div class="hist-row"><span>vs ${h.bot} (${h.diff})</span><span>${h.result}</span><span>${h.score}</span><span>${h.date}</span></div>`).join("")
    : `<div>No completed matches yet. Play a match in Battle Arena!</div>`;

  const achs = [
    ["Deadeye", profile.wins >= 1],
    ["First Blood", total >= 1],
    ["Untouchable", profile.bestPower >= 150],
    ["Thunderstrike", profile.bestPower >= 200],
    ["Elemental Master", Object.keys(profile.elements).length >= 6],
    ["Legendary", (profile.bots.hard?.w || 0) >= 1],
  ];
  document.getElementById("ach-grid").innerHTML = achs.map(([name, ok]) =>
    `<div class="ach-item ${ok ? "unlocked" : ""}">${ok ? "🏆" : "🔒"}<br/>${name}</div>`
  ).join("");
}

function renderRulesGuide() {
  const realmsEl = document.getElementById("realms-grid");
  if (!realmsEl || !state.config.realms) return;
  realmsEl.innerHTML = state.config.realms.map(r => `
    <div class="realm-card">
      <div class="realm-name">${r.name.toUpperCase()} COMBO</div>
      <div class="realm-elems">
        ${r.elements.map(e => `<span class="elem-pill" style="background:${ELEM_COLORS[e]}">${e}</span>`).join("")}
      </div>
      <div class="realm-law">${r.law}</div>
    </div>`).join("");
}

function renderCodex() {
  const filters = ["ALL", ...state.config.elements];
  document.getElementById("codex-filters").innerHTML = filters.map(f =>
    `<button class="filter-pill ${state.codexFilter === f ? "active" : ""}" data-f="${f}">${f}</button>`
  ).join("");
  document.querySelectorAll(".filter-pill").forEach(btn => {
    btn.addEventListener("click", () => {
      state.codexFilter = btn.dataset.f;
      renderCodex();
    });
  });

  const countEl = document.getElementById("codex-count");
  if (countEl) countEl.textContent = state.config.weapons.length;
  const list = state.config.weapons.filter(w => state.codexFilter === "ALL" || w.Element === state.codexFilter);
  if (!list.some(w => w.name === state.codexSelected) && list.length) state.codexSelected = list[0].name;

  document.getElementById("codex-list").innerHTML = list.map(w => `
    <div class="codex-item ${w.name === state.codexSelected ? "active" : ""}" data-name="${w.name}">
      <span>${w.name}</span>
      <span class="elem-pill" style="background:${ELEM_COLORS[w.Element]}">${w.Element} • ${w.Damage}</span>
    </div>`).join("");
  document.querySelectorAll(".codex-item").forEach(el => {
    el.addEventListener("click", () => {
      state.codexSelected = el.dataset.name;
      renderCodex();
    });
  });

  const sel = state.weaponMap[state.codexSelected];
  const col = ELEM_COLORS[sel.Element];
  document.getElementById("showcase-arrow").innerHTML = arrowSvg(sel.Element, 165);
  document.getElementById("showcase-title").textContent = sel.name.toUpperCase();
  const tier = sel.Damage >= 34 ? "APEX" : (sel.Damage >= 30 ? "EPIC" : (sel.Damage >= 26 ? "RARE" : "COMMON"));
  document.getElementById("showcase-sub").textContent = `${tier} • ${sel.Element.toUpperCase()} ELEMENT`;

  const strongElems = state.config.effectiveness.filter(e => e.attacker === sel.Element && e.multiplier >= 1.5).map(e => e.defender);
  const weakElems = state.config.effectiveness.filter(e => e.attacker === sel.Element && e.multiplier < 1).map(e => e.defender);
  const pCard = state.config.power_cards?.[sel.Element] || { power: sel.Element.toUpperCase(), mystery: "", hidden: "" };
  const realmObj = (state.config.realms || []).find(r => r.elements.includes(sel.Element));

  document.getElementById("codex-stat-pills").innerHTML = `
    <div class="c-pill">BASE DMG: ${sel.Damage}</div>
    <div class="c-pill">${sel.Element.toUpperCase()}</div>
    <div class="c-pill">${(realmObj?.name || tier).toUpperCase()}</div>`;

  document.getElementById("codex-details").innerHTML = `
    <div class="power-hero-box">
      <div class="power-hero-label">ELEMENTAL POWER</div>
      <div class="power-hero-title">${pCard.power}</div>
      <div class="power-hero-desc">${pCard.mystery}</div>
    </div>
    <div class="hidden-effect-box">
      <div class="hidden-effect-title">✦ HIDDEN EFFECT &amp; COMBO LORE</div>
      <div class="hidden-effect-desc">${pCard.hidden}</div>
    </div>
    <div class="matchup-row">
      <div class="matchup-box">
        <div class="matchup-head win">▲ STRONG AGAINST</div>
        <div class="matchup-chips">${strongElems.map(d => `<span class="elem-pill" style="background:${ELEM_COLORS[d]}">${d}</span>`).join("") || "None"}</div>
      </div>
      <div class="matchup-box">
        <div class="matchup-head lose">▼ WEAK AGAINST</div>
        <div class="matchup-chips">${weakElems.map(d => `<span class="elem-pill" style="background:${ELEM_COLORS[d]}">${d}</span>`).join("") || "None"}</div>
      </div>
    </div>`;
}

init();
