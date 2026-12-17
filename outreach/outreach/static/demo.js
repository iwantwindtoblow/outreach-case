/*
 * A prospect's personal demo page, served by the review server at /demo/<token>: what we noticed on their site,
 * a chat in which the assistant handles exactly those moments on their data, the savings calculator, and a
 * booking form. Data: GET /api/demo/<token> (the token is random, never the business id). What the visitor does
 * is reported to POST /api/demo/event and stored in the local events table. ?preview (the review page's link)
 * shows any demo and reports nothing.
 *
 * The data contract is the one outreach/demo.py writes:
 *   {id, brand, site, intro, issues: [{scene, noticed, solved, saves}], prep,
 *    chat: {bot: {name, status}, scenes, fields: [{key, label}], table: {title, cols, rows, added, confirmed},
 *           beats: [{scene, from: in|bot, text, time, day, buttons, tap, fills, row: add|confirm, focus}], hours?},
 *    calc: [{key, value, source: site|assumption, note}]}
 */
(() => {
  "use strict";
  const TOKEN = decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "");
  const PREVIEW = new URLSearchParams(location.search).has("preview");
  const PHONE_Q = "(max-width:760px)";
  const app = document.getElementById("app");

  // h("div", {class: "x"}, "text", child, ...): DOM without innerHTML, so the model's text is never parsed as HTML
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === undefined || v === null || v === false) continue;
      if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if (k === "class") el.className = v;
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) if (kid !== undefined && kid !== null && kid !== false) el.append(kid instanceof Node ? kid : String(kid));
    return el;
  }

  // ---------------------------------------------------------------- the page

  function block(id, title, sub, body) {
    return h("section", { class: "blk", id }, h("div", { class: "side" }, h("h2", {}, title), sub && h("span", { class: "small" }, sub)), h("div", {}, body));
  }

  function toBooking() {
    document.getElementById("cta")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function page(d) {
    document.title = `Демо для ${d.brand} · AlexGPT`;
    const issues = h(
      "div",
      { class: "issues" },
      d.issues.map((x, i) =>
        h(
          "div",
          { class: "card issue" },
          h("span", { class: "n" }, i + 1),
          h("div", {}, h("b", { class: "scene" }, x.scene), h("p", {}, x.noticed), h("div", { class: "lbl" }, "Як це вирішує асистент"), h("p", {}, x.solved), h("p", { class: "saves" }, x.saves)),
        ),
      ),
    );
    app.replaceChildren(
      h(
        "div",
        { class: "demo-page" },
        h(
          "header",
          { class: "hero" },
          h(
            "div",
            { class: "wrap demo-head", id: "hero" },
            h("div", { class: "tags" }, h("span", { class: "tag" }, `Демо для ${d.brand}`), h("span", { class: "tag" }, "на даних з вашого сайту")),
            h("h1", {}, "Як асистент відповідав би вашим клієнтам"),
            h("p", { class: "lead" }, d.intro),
            h("button", { type: "button", class: "btn primary", onclick: toBooking }, "Обрати час для короткого дзвінка"),
          ),
        ),
        h(
          "main",
          { class: "wrap" },
          block("noticed", "Що ми помітили", "І як асистент закриває саме це. Номери збігаються з кроками в чаті нижче.", issues),
          block("chat", "Як це виглядає", "Приклад розмови на основі інформації з вашого сайту. Імена клієнтів умовні.", chatPlayer(d.chat, 1.9)),
          block("calc", "Скільки це може заощадити", "Оцінка на основі вашого сайту та наших припущень.", calculator(d.calc)),
          block(
            "next",
            "Що далі",
            null,
            h("div", { class: "stack" }, h("p", { class: "lead" }, d.prep), h("p", { class: "small" }, "Перший дзвінок безкоштовний. Пілот триває 14 днів: один канал і найчастіші питання ваших клієнтів.")),
          ),
          booking(),
        ),
      ),
    );
  }

  function missing() {
    document.title = "Демо не знайдено";
    app.replaceChildren(h("div", { class: "wrap gone" }, h("h1", {}, "Демо не знайдено"), h("p", { class: "lead" }, "Можливо, посилання застаріло. Напишіть нам, і ми надішлемо нове.")));
  }

  // ---------------------------------------------------------------- booking

  function booking() {
    const msg = h("p", { class: "small book-msg", role: "status" });
    const form = h(
      "form",
      { class: "book card" },
      h("label", {}, h("span", {}, "Ваше ім'я"), h("input", { name: "name", required: true, autocomplete: "name" })),
      h("label", {}, h("span", {}, "Email"), h("input", { name: "email", type: "email", required: true, autocomplete: "email" })),
      h("label", {}, h("span", {}, "Зручний час"), h("input", { name: "start", type: "datetime-local", required: true })),
      h("button", { type: "submit", class: "btn primary" }, "Записатися на дзвінок"),
      msg,
    );
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (PREVIEW) {
        msg.textContent = "Перегляд: запис звідси не надсилається.";
        return;
      }
      const body = Object.fromEntries(new FormData(form));
      try {
        const r = await fetch("/api/demo/book", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ t: TOKEN, ...body }) });
        const j = await r.json();
        msg.textContent = j.ok ? "Дякуємо! Запит на дзвінок надіслано." : "Не вдалося записатися. Спробуйте ще раз.";
        if (j.ok) form.querySelector("button").disabled = true;
      } catch {
        msg.textContent = "Не вдалося записатися. Спробуйте ще раз.";
      }
    });
    return h("section", { class: "blk", id: "cta" }, h("div", { class: "side" }, h("h2", {}, "Обрати час для дзвінка"), h("span", { class: "small" }, "Покажемо, як це працюватиме на ваших даних.")), form);
  }

  // ---------------------------------------------------------------- calculator (formulas fixed here, never written by a model)

  const SPEC = {
    enquiries: { label: "Звернень на місяць", unit: "", min: 0, max: 5000, step: 10 },
    repeat: { label: "Частка типових питань", unit: "%", min: 0, max: 100, step: 5 },
    minutes: { label: "Хвилин на одне звернення", unit: "хв", min: 0, max: 60, step: 1 },
    hourly: { label: "Вартість години співробітника", unit: "грн", min: 0, max: 2000, step: 10 },
    after: { label: "Звернень у неробочий час", unit: "%", min: 0, max: 100, step: 5 },
    lost: { label: "З них не повертаються без швидкої відповіді", unit: "%", min: 0, max: 100, step: 1 },
    value: { label: "Середній чек або цінність клієнта", unit: "грн", min: 0, max: 1000000, step: 50 },
  };
  const ORDER = ["enquiries", "repeat", "minutes", "hourly", "after", "lost", "value"];
  const fmt = (n) => Math.round(n).toLocaleString("uk-UA").replace(/,/g, " ");

  function calculator(inputs) {
    const meta = Object.fromEntries(inputs.map((i) => [i.key, i]));
    const v = Object.fromEntries(ORDER.map((k) => [k, meta[k] ? Number(meta[k].value) || 0 : 0]));
    const keys = ORDER.filter((k) => meta[k]);
    const out = h("div", { class: "calc-out" });

    function results() {
      const hours = (v.enquiries * v.repeat * v.minutes) / 100 / 60;
      const staff = hours * v.hourly;
      const after = (v.enquiries * v.after) / 100;
      const kept = (after * v.lost) / 100;
      const revenue = kept * v.value;
      out.replaceChildren(
        ...[
          ["Часу команди", `${fmt(hours)} год/міс`, "на типові питання, які бере асистент"],
          ["Вартість цього часу", `${fmt(staff)} грн/міс`, "години × вартість години"],
          ["Відповідь одразу", `${fmt(after)} звернень/міс`, "що приходять у неробочий час"],
          ["Можливий додатковий дохід", `${fmt(revenue)} грн/міс`, `якщо ${fmt(kept)} з них не загубляться`],
        ].map(([l, n, s]) => h("div", { class: "card" }, h("span", { class: "lbl" }, l), h("b", {}, n), h("span", { class: "small" }, s))),
      );
    }

    const rows = keys.map((k) => {
      const s = SPEC[k];
      const input = h("input", { type: "number", inputmode: "decimal", min: s.min, max: s.max, step: s.step, value: v[k] });
      input.addEventListener("input", () => {
        v[k] = Math.max(s.min, Number(input.value) || 0);
        results();
      });
      return h(
        "label",
        { class: "calc-row" },
        h("span", { class: "calc-l" }, s.label, meta[k].source === "site" && h("small", { class: "src" }, "з вашого сайту")),
        h("span", { class: "calc-f" }, input, s.unit && h("i", {}, s.unit)),
      );
    });
    results();
    return h(
      "div",
      { class: "calc" },
      out,
      h("details", { class: "calc-more", open: !matchMedia(PHONE_Q).matches }, h("summary", {}, "Числа, з яких це пораховано: змініть будь-яке"), h("div", { class: "calc-in" }, rows)),
      h(
        "details",
        { class: "calc-why" },
        h("summary", {}, "Звідки ці числа"),
        h(
          "ul",
          {},
          keys.map((k) => h("li", {}, h("b", {}, SPEC[k].label + ":"), " ", meta[k].source === "site" ? "з вашого сайту" : "наше припущення", meta[k].note ? `, ${meta[k].note}` : "")),
        ),
      ),
      h("p", { class: "small" }, "Це оцінка, а не обіцянка. На дзвінку перевіримо її на ваших реальних даних."),
    );
  }

  // ---------------------------------------------------------------- chat player

  /*
   * Plays one conversation beat by beat: the scene list on the left, a Telegram-style chat on the right with the
   * booking card it fills and the table it writes to. Starts with the first message showing, plays when it scrolls
   * into view, pauses when it leaves. pace > 1 plays slower so every message can be read. With reduced motion the
   * whole conversation shows at once.
   */
  function chatPlayer(mock, pace) {
    const beats = mock.beats || [];
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const firstMsg = beats.findIndex((b) => b.from);
    const start = firstMsg < 0 ? 0 : firstMsg + 1;
    const st = { shown: reduce ? beats.length : start, typing: false, playing: false, userPaused: false, inView: false };
    let timers = [];

    const delayFor = (b) => (b.day ? 500 : b.row ? 700 : b.from === "bot" ? 350 : b.tap !== undefined ? 1100 : 650 + Math.min(900, (b.text || "").length * 14));

    const steps = h("ol", { class: "steps" });
    const label = h("span", { class: "lbl" });
    const playBtn = h("button", { type: "button", class: "btn sm", onclick: toggle });
    const clock = h("div", { class: "cm-clock" });
    const who = h("small", {});
    const list = h("div", { class: "tg-list" });
    const card = h("div", { class: "cm-card" });
    const table = h("div", { class: "cm-table" });
    const root = h(
      "div",
      { class: "chatplayer" },
      steps,
      h(
        "div",
        { class: "screen", role: "group", "aria-label": "Приклад розмови з асистентом" },
        h("div", { class: "screen-top" }, label, reduce ? null : playBtn),
        clock,
        h(
          "div",
          { class: "cm-body" },
          h(
            "div",
            { class: "tg" },
            h("div", { class: "tg-head" }, h("span", { class: "tg-ava", "aria-hidden": "true" }, (mock.bot?.name || "?").slice(0, 1).toLowerCase()), h("span", { class: "tg-who" }, h("b", {}, mock.bot?.name || ""), who)),
            list,
            h("div", { class: "tg-input", "aria-hidden": "true" }, "Повідомлення"),
          ),
          h("div", { class: "cm-side" }, card, table),
        ),
      ),
    );

    function stop() {
      timers.forEach(clearTimeout);
      timers = [];
      st.typing = false;
    }

    function schedule() {
      stop();
      if (!st.playing) return;
      if (st.shown >= beats.length) {
        st.playing = false;
        return render();
      }
      const next = beats[st.shown];
      const prev = beats[st.shown - 1];
      const hold = prev?.focus ? (prev.focus === "table" ? 2700 : 900) : 0;
      const reading = pace > 1 && prev?.from === "bot" ? Math.min(5000, (prev.text || "").length * 45) : 0;
      const wait = pace * (delayFor(next) + hold) + reading;
      const advance = () => {
        st.typing = false;
        st.shown += 1;
        render();
        schedule();
      };
      if (next.from === "bot") {
        timers.push(setTimeout(() => ((st.typing = true), render()), wait));
        timers.push(setTimeout(advance, wait + pace * 750));
      } else timers.push(setTimeout(advance, wait));
    }

    function play(on) {
      st.playing = on && st.shown < beats.length;
      schedule();
      render();
    }

    function toggle() {
      if (st.playing) {
        st.userPaused = true;
        return play(false);
      }
      st.userPaused = false;
      if (st.shown >= beats.length) st.shown = start;
      play(true);
    }

    function jump(i) {
      let end = 0;
      beats.forEach((b, j) => {
        if (b.scene <= i) end = j + 1;
      });
      st.userPaused = true;
      st.shown = end;
      play(false);
    }

    function render() {
      const visible = beats.slice(0, st.shown);
      const last = visible[visible.length - 1];
      const upcoming = beats[st.shown];
      const done = st.shown >= beats.length;
      const scene = (st.typing && upcoming ? upcoming.scene : last?.scene) ?? 0;
      const focus = reduce || done ? null : last?.focus;

      steps.replaceChildren(
        ...(mock.scenes || []).map((s, i) =>
          h("li", {}, h("button", { type: "button", class: `stepbtn${i < scene ? " past" : ""}`, "aria-current": i === scene ? "true" : null, onclick: () => jump(i) }, h("i", {}, i + 1), h("span", {}, s))),
        ),
      );
      label.textContent = `Крок ${scene + 1} з ${(mock.scenes || []).length}: ${(mock.scenes || [])[scene] || ""}`;
      playBtn.textContent = st.playing ? "Пауза" : done ? "Ще раз" : "Відтворити";
      who.textContent = st.typing ? "друкує…" : mock.bot?.status || "";

      // the story's clock: the last day and time shown so far; open or closed by the business's hours
      let day = beats.find((b) => b.day)?.day || "";
      let time = beats.find((b) => b.time)?.time || "";
      visible.forEach((b, i) => {
        if (b.day) {
          day = b.day;
          time = beats.slice(i + 1).find((n) => n.time)?.time || time;
        }
        if (b.time) time = b.time;
      });
      const hrs = mock.hours;
      const closed = hrs && time ? time >= hrs.close || time < hrs.open : null;
      clock.className = `cm-clock${closed === true ? " closed" : closed === false ? " open" : ""}`;
      clock.replaceChildren(...(time ? [h("span", {}, day ? `${day}, ` : "", h("b", {}, time)), closed !== null && h("span", { class: "cm-clock-s" }, closed ? "зачинено" : "відчинено")] : []));

      // messages; a tap shows as the button's text, sent by the client
      let lastKb = -1;
      const chosen = new Map();
      visible.forEach((b, i) => {
        if (b.from === "bot" && b.buttons) lastKb = i;
        if (b.tap !== undefined && lastKb >= 0) chosen.set(lastKb, b.tap);
      });
      let lastTime = "";
      const msgs = [];
      visible.forEach((b, i) => {
        if (b.day) return msgs.push(h("div", { class: "tg-day" }, h("span", {}, b.day)));
        if (!b.from) return;
        const t = b.time || lastTime;
        lastTime = t;
        if (b.from === "bot") {
          const kb =
            b.buttons &&
            h(
              "div",
              { class: `tg-kb${i === lastKb && focus === "buttons" ? " hot" : ""}` },
              b.buttons.map((txt, j) => h("span", { class: `tg-key${chosen.get(i) === j ? " on" : ""}` }, txt)),
            );
          return msgs.push(h("div", { class: "tg-msg bot" }, h("div", { class: "tg-bub" }, b.text || "", h("span", { class: "tg-time" }, t)), kb));
        }
        let text = b.text;
        if (b.tap !== undefined && !text)
          for (let k = i - 1; k >= 0; k--)
            if (visible[k].from === "bot" && visible[k].buttons) {
              text = visible[k].buttons[b.tap];
              break;
            }
        msgs.push(h("div", { class: "tg-msg in" }, h("div", { class: "tg-bub" }, text || "", h("span", { class: "tg-time" }, `${t} ✓✓`))));
      });
      if (st.typing) msgs.push(h("div", { class: "tg-msg bot" }, h("div", { class: "tg-bub tg-dots", "aria-label": "друкує" }, h("i"), h("i"), h("i"))));
      list.replaceChildren(...msgs);
      list.scrollTop = list.scrollHeight;

      // the booking card the chat fills in
      const fills = Object.assign({}, ...visible.map((b) => b.fills || {}));
      card.className = `cm-card${focus === "card" ? " hot" : ""}`;
      card.replaceChildren(
        h("div", { class: "lbl" }, "Картка запису"),
        h("dl", {}, (mock.fields || []).map((f) => h("div", { class: fills[f.key] ? "set" : null }, h("dt", {}, f.label), h("dd", {}, fills[f.key] ?? "—")))),
      );

      // the table: existing rows plus ours, in time order
      const tb = mock.table || { title: "", cols: [], rows: [], added: [] };
      const rowState = visible.some((b) => b.row === "confirm") ? "confirmed" : visible.some((b) => b.row === "add") ? "added" : null;
      const rows = (tb.rows || []).map((r) => ({ cells: r, ours: false }));
      if (rowState && tb.added?.length) {
        const cells = [...tb.added];
        if (rowState === "confirmed" && tb.confirmed) cells[cells.length - 1] = tb.confirmed;
        rows.push({ cells, ours: true });
        rows.sort((a, b) => String(a.cells[0]).localeCompare(String(b.cells[0])));
      }
      table.className = `cm-table${focus === "table" ? " hot" : ""}`;
      table.replaceChildren(
        h("div", { class: "lbl" }, tb.title),
        h(
          "div",
          { class: "cm-tscroll" },
          h(
            "table",
            {},
            h("thead", {}, h("tr", {}, (tb.cols || []).map((c) => h("th", {}, c)))),
            h("tbody", {}, rows.map((r) => h("tr", { class: r.ours ? `ours ${rowState}` : null }, r.cells.map((c, j) => h("td", { class: j === r.cells.length - 1 ? "status" : null }, c))))),
          ),
        ),
      );
    }

    if ("IntersectionObserver" in window && !reduce)
      new IntersectionObserver(
        ([e]) => {
          st.inView = e.isIntersecting;
          if (!st.inView && st.playing) play(false);
          else if (st.inView && !st.userPaused && !st.playing && st.shown < beats.length) play(true);
        },
        { threshold: 0.25 },
      ).observe(root);
    render();
    return root;
  }

  // ---------------------------------------------------------------- visit tracking

  /*
   * What a visitor does, reported against the page's token. No cookies: the token says which business the page is
   * for; a random id per tab tells visits apart.
   *   open     the page loaded (phone or desktop, screen width, where they came from)
   *   beat     every 15 s while the tab is in view: seconds in view so far, how far down, chat step reached
   *   section  a block came into view for the first time (noticed, chat, calc, next, cta)
   *   calc     a calculator number changed: which one, from what to what (sent after they stop typing)
   *   toggle   a fold-out opened or closed
   *   click    a button or link: its text and the block it is in
   *   leave    the tab was hidden or closed: total seconds in view
   * Bookings are recorded by the server when the form is sent, never reported by the browser.
   */
  function track(token) {
    const session = Math.random().toString(36).slice(2, 12);
    const send = (k, d) => {
      const body = JSON.stringify({ t: token, s: session, k, d });
      // sendBeacon survives the tab closing; plain text avoids a preflight
      if (!navigator.sendBeacon?.("/api/demo/event", new Blob([body], { type: "text/plain" }))) fetch("/api/demo/event", { method: "POST", body, keepalive: true }).catch(() => {});
    };
    let visible = 0;
    let since = document.visibilityState === "visible" ? Date.now() : 0;
    let maxDepth = 0;
    let maxStep = 0;
    const secs = () => Math.round((visible + (since ? Date.now() - since : 0)) / 1000);
    const depth = () => Math.min(100, Math.round(((scrollY + innerHeight) / Math.max(1, document.documentElement.scrollHeight)) * 100));
    const chatStep = () => {
      const m = document.querySelector(".chatplayer .screen-top .lbl")?.textContent?.match(/(\d+)/);
      return m ? Number(m[1]) : 0;
    };
    const block = (el) => el?.closest(".blk, #hero")?.id || "page";

    send("open", { w: innerWidth, phone: matchMedia(PHONE_Q).matches, ref: document.referrer ? new URL(document.referrer).hostname : "", lang: navigator.language });

    addEventListener("scroll", () => (maxDepth = Math.max(maxDepth, depth())), { passive: true });
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden") {
        if (since) visible += Date.now() - since;
        since = 0;
        send("leave", { secs: secs(), depth: maxDepth, step: maxStep });
      } else if (!since) since = Date.now();
    });
    setInterval(() => {
      if (document.visibilityState !== "visible") return;
      maxStep = Math.max(maxStep, chatStep());
      send("beat", { secs: secs(), depth: maxDepth, step: maxStep });
    }, 15000);

    const seen = new Set();
    const io = new IntersectionObserver(
      (es) =>
        es.forEach((e) => {
          const id = e.target.id;
          if (e.isIntersecting && id && !seen.has(id)) {
            seen.add(id);
            send("section", { id, secs: secs() });
          }
        }),
      { threshold: 0.3 },
    );
    document.querySelectorAll(".demo-page .blk[id]").forEach((el) => io.observe(el));

    document.addEventListener(
      "click",
      (ev) => {
        const el = ev.target?.closest?.("button, a, summary");
        if (!el || el.tagName === "SUMMARY") return; // fold-outs are reported by "toggle"
        const inChat = !!el.closest(".chatplayer");
        if (inChat) maxStep = Math.max(maxStep, chatStep());
        send("click", { text: (el.textContent || el.getAttribute("aria-label") || "").trim().slice(0, 80), href: el.tagName === "A" ? el.href : undefined, in: block(el), step: inChat ? chatStep() : undefined });
      },
      true,
    );
    document.addEventListener(
      "toggle",
      (ev) => {
        const d = ev.target;
        if (d.tagName !== "DETAILS") return;
        send("toggle", { what: d.querySelector("summary")?.textContent?.trim().slice(0, 80), open: d.open, in: block(d) });
      },
      true,
    );

    // calculator: one event per field after the visitor stops typing, with the value they started from
    const from = new Map();
    const timers = new Map();
    document.addEventListener("focusin", (ev) => ev.target.closest?.(".calc") && !from.has(ev.target) && from.set(ev.target, ev.target.value), true);
    document.addEventListener(
      "input",
      (ev) => {
        const i = ev.target;
        if (!i.closest?.(".calc")) return;
        if (!from.has(i)) from.set(i, i.defaultValue);
        clearTimeout(timers.get(i));
        timers.set(
          i,
          setTimeout(() => {
            const label = i.closest(".calc-row")?.querySelector(".calc-l")?.childNodes[0]?.textContent?.trim();
            if (from.get(i) !== i.value) send("calc", { field: label, from: Number(from.get(i)), to: Number(i.value) });
            from.set(i, i.value);
          }, 1200),
        );
      },
      true,
    );
    addEventListener("pagehide", () => send("leave", { secs: secs(), depth: maxDepth, step: maxStep, closed: true }));
  }

  // ---------------------------------------------------------------- start

  fetch(`/api/demo/${encodeURIComponent(TOKEN)}${PREVIEW ? "?preview" : ""}`)
    .then((r) => (r.ok ? r.json() : null))
    .then((d) => {
      if (!d) return missing();
      page(d);
      if (!PREVIEW) track(TOKEN);
    })
    .catch(missing);
})();
