(async function () {
  const $ = id => document.getElementById(id);
  const main = $("main"), sidebar = $("sidebar"), layout = $("layout"), tocToggle = $("tocToggle");
  const SITE_TITLE = document.title;
  const KEY = "agent-course-done";

  // 学习进度只存在当前浏览器里；隐私模式下可能存不了，读写都要兜底
  const store = {
    all() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } },
    set(id, done) {
      const d = this.all();
      if (done) d[id] = Date.now(); else delete d[id];
      try { localStorage.setItem(KEY, JSON.stringify(d)); return true; } catch { return false; }
    }
  };

  async function getText(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${url} 返回 ${r.status}`);
    return r.text();
  }

  let course;
  try {
    course = JSON.parse(await getText("content/curriculum.json"));
  } catch (e) {
    main.innerHTML = location.protocol === "file:"
      ? `<div class="lesson"><h1>需要用本地服务器打开</h1><p>浏览器不允许直接双击打开的网页读取课程文件。请在项目根目录运行下面的命令，然后访问 <a href="http://localhost:8000">http://localhost:8000</a>。</p><pre><code>python -m http.server 8000 -d site</code></pre></div>`
      : `<p class="loading">课程目录没有加载成功，请刷新重试。（${e.message}）</p>`;
    return;
  }
  const lessons = course.stages.flatMap(s => s.lessons.map(l => ({ ...l, stage: s })));
  const ready = lessons.filter(l => l.status === "done");
  const hours = m => Math.round(m / 60 * 10) / 10;
  const sum = ls => ls.reduce((a, l) => a + l.minutes, 0);

  function drawProgress() {
    const done = store.all();
    $("topProgress").textContent = `已学完 ${lessons.filter(l => done[l.id]).length} / ${lessons.length} 课`;
  }

  function lessonState(l, done) {
    if (done[l.id]) return ["ok", "已学完"];
    return l.status === "done" ? ["ready", `约 ${l.minutes} 分钟`] : ["", "待编写"];
  }

  function renderHome() {
    document.title = SITE_TITLE;
    sidebar.hidden = tocToggle.hidden = true;
    layout.classList.remove("with-sidebar");
    const done = store.all();
    const next = ready.find(l => !done[l.id]);
    const learned = lessons.filter(l => done[l.id]);
    const weeks = Math.ceil(sum(lessons) / 60 / course.hoursPerWeek);

    const think = learned.length === 0
      ? `你会写 Java，懂接口、数据库和线上系统。差的是大模型这一块：怎么调用它、怎么让它用工具、怎么让它可靠。先从“Agent 到底是什么”开始。`
      : next ? `你已经学完 ${learned.length} 课，共 ${hours(sum(learned))} 小时。接下来学 ${next.id}“${next.title}”。`
             : `已经写好的 ${ready.length} 课你都学完了。`;
    const act = next
      ? `<p>${next.id} ${next.title}，约 ${next.minutes} 分钟。</p><a class="btn btn-main" href="#/${next.id}">${learned.length ? "继续学习" : "开始第一课"}</a>`
      : `<p>让 Claude 按 PROGRESS.md 接着编写后面的课程，等新课时先复习一遍练习。</p>`;

    main.innerHTML = `<div class="home">
      <h1>${course.title}</h1>
      <div class="trace">
        <div class="trace-row is-think"><div class="trace-label">思考</div><div class="trace-body"><p>${think}</p></div></div>
        <div class="trace-row is-act"><div class="trace-label">行动</div><div class="trace-body">${act}</div></div>
        <div class="trace-row is-obs"><div class="trace-label">观察</div><div class="trace-body"><p>全程 ${lessons.length} 课，约 ${Math.round(sum(lessons) / 60)} 小时，每周学 ${course.hoursPerWeek} 小时大约 ${weeks} 周。目前写好了 ${ready.length} 课，其余会陆续补上。</p></div></div>
      </div>
      <p class="home-note">Agent 就是这样工作的：想一步，做一步，看结果，再想下一步。每节课也按这个顺序来。学习进度保存在当前浏览器里，换设备不会同步。</p>
      <h2>学习路线</h2>
      ${course.stages.map(s => stageHtml(s, done, next)).join("")}
    </div>`;
  }

  function stageHtml(s, done, next) {
    const items = `<ul class="lesson-list">${s.lessons.map(l => {
      const [cls, text] = lessonState(l, done);
      return `<li><a class="${l.status === "done" ? "" : "todo"}" href="#/${l.id}"><span class="lesson-no">${l.id}</span><span class="lesson-title">${l.title}</span><span class="lesson-state ${cls}">${text}</span></a></li>`;
    }).join("")}</ul>`;
    const open = s.lessons.some(l => l.status === "done") || (next && next.stage.id === s.id);
    return `<section class="stage"><div><h3>${s.title}</h3><div class="stage-meta">阶段 ${s.id}，${s.lessons.length} 课，约 ${hours(sum(s.lessons))} 小时</div></div>
      <div><p class="stage-goal">${s.outcome}</p><details${open ? " open" : ""}><summary>查看 ${s.lessons.length} 节课</summary>${items}</details></div></section>`;
  }

  function renderSidebar(current) {
    const done = store.all();
    sidebar.hidden = tocToggle.hidden = false;
    layout.classList.add("with-sidebar");
    sidebar.innerHTML = course.stages.map(s => `<h2>${s.title}</h2>${s.lessons.map(l =>
      `<a href="#/${l.id}" class="${l.status === "done" ? "" : "todo"}"${l.id === current ? ' aria-current="page"' : ""}><span>${l.id}</span><span>${l.title}</span>${done[l.id] ? '<span class="tick" aria-label="已学完">✓</span>' : ""}</a>`).join("")}`).join("");
    const cur = sidebar.querySelector("[aria-current]");
    if (cur) sidebar.scrollTop = cur.offsetTop - sidebar.clientHeight / 2;
  }

  let renderId = 0;
  async function renderLesson(id) {
    const myRender = ++renderId;
    const i = lessons.findIndex(l => l.id === id);
    if (i < 0) { location.hash = "#/"; return; }
    const l = lessons[i];
    document.title = `${l.id} ${l.title} | AI Agent 学习`;
    renderSidebar(id);

    let body;
    if (l.status !== "done") {
      body = `<section class="think"><h2>这节课会讲什么</h2><p>这节课还没有编写，计划包含：</p><ul>${l.points.map(p => `<li>${p}</li>`).join("")}</ul></section>`;
    } else {
      try { body = await getText(`content/lessons/${id}.html`); }
      catch (e) { body = `<p class="warn">课程内容没有加载成功，请刷新重试。（${e.message}）</p>`; }
    }
    if (myRender !== renderId) return; // 加载期间用户已经点到别的课

    const prev = lessons[i - 1], next = lessons[i + 1];
    main.innerHTML = `<article class="lesson"><header><h1>${l.title}</h1><p class="lesson-meta">${l.id}，${l.stage.title}，约 ${l.minutes} 分钟</p></header>
      <div id="lessonBody">${body}</div>
      <div class="lesson-end">${l.status === "done" ? `<button type="button" class="btn" id="doneBtn"></button>` : ""}
      ${prev ? `<a class="btn" href="#/${prev.id}">上一课</a>` : ""}${next ? `<a class="btn next" href="#/${next.id}">下一课：${next.title}</a>` : ""}</div></article>`;

    const btn = $("doneBtn");
    if (btn) {
      const draw = () => {
        const done = !!store.all()[id];
        btn.textContent = done ? "✓ 已学完，点击取消" : "标记为已学完";
        btn.classList.toggle("btn-main", !done);
      };
      btn.addEventListener("click", () => {
        if (!store.set(id, !store.all()[id])) btn.insertAdjacentText("afterend", "浏览器禁止了本地存储，进度没有保存。");
        draw(); drawProgress(); renderSidebar(id);
      });
      draw();
    }
    await enhance($("lessonBody"));
    window.scrollTo(0, 0);
    main.focus({ preventScroll: true });
  }

  // 把课程 HTML 里的约定标记变成可交互的内容
  async function enhance(root) {
    // <pre data-src="文件名">：直接读取 site/code 下的源文件，网页和可运行代码永远一致
    await Promise.all([...root.querySelectorAll("pre[data-src]")].map(async pre => {
      const file = pre.dataset.src;
      try { codebox(pre, await getText(`code/${file}`), langOf(file), `site/code/${file}`); }
      catch (e) { pre.textContent = `代码没有加载成功：${e.message}`; }
    }));
    root.querySelectorAll("pre[data-lang]").forEach(pre =>
      codebox(pre, pre.textContent.replace(/^\n|\s+$/g, ""), pre.dataset.lang, pre.dataset.title || ""));
    root.querySelectorAll(".quiz").forEach(quiz);
    root.querySelectorAll("table").forEach(t => {
      const w = document.createElement("div"); w.className = "table-wrap"; t.replaceWith(w); w.append(t);
    });
    root.querySelectorAll("[data-widget]").forEach(el => WIDGETS[el.dataset.widget](el));
  }

  const langOf = f => ({ py: "python", java: "java", json: "json" })[f.split(".").pop()] || "text";
  const LANG_NAME = { python: "Python", java: "Java", json: "JSON", powershell: "PowerShell", text: "" };

  function codebox(pre, src, lang, title) {
    const box = document.createElement("div");
    box.className = "codebox";
    box.innerHTML = `<div class="codebox-bar"><span></span><button type="button">复制</button></div><pre tabindex="0"><code>${highlight(src.replace(/\r\n/g, "\n").trimEnd(), lang)}</code></pre>`;
    box.querySelector("span").textContent = title || LANG_NAME[lang] || "";
    const b = box.querySelector("button");
    b.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(src); b.textContent = "已复制"; }
      catch { b.textContent = "复制失败，请手动选中"; }
      setTimeout(() => { b.textContent = "复制"; }, 1600);
    });
    pre.replaceWith(box);
  }

  // <div class="quiz" data-answer="正确选项序号，从 1 开始"><p>题目</p><ol><li>选项</li></ol><p class="why">解释</p></div>
  function quiz(el) {
    const answer = +el.dataset.answer - 1, list = el.querySelector("ol"), why = el.querySelector(".why");
    why.hidden = true;
    why.setAttribute("role", "status");
    const opts = [...list.children].map((li, i) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "quiz-opt"; b.innerHTML = li.innerHTML;
      b.addEventListener("click", () => {
        opts.forEach(o => { o.disabled = true; });
        opts[answer].classList.add("right");
        if (i !== answer) b.classList.add("wrong");
        why.insertAdjacentHTML("afterbegin", `<strong>${i === answer ? "答对了。" : "不对。"}</strong>`);
        why.hidden = false;
      });
      return b;
    });
    list.replaceWith(...opts);
  }

  function route() {
    sidebar.classList.remove("open");
    tocToggle.setAttribute("aria-expanded", "false");
    drawProgress();
    const m = location.hash.match(/^#\/(\d+-\d+)$/);
    if (m) renderLesson(m[1]);
    else if (location.hash === "#main") main.focus();
    else { renderId++; renderHome(); window.scrollTo(0, 0); }
  }
  tocToggle.addEventListener("click", () => {
    const open = sidebar.classList.toggle("open");
    tocToggle.setAttribute("aria-expanded", String(open));
  });
  window.addEventListener("hashchange", route);
  route();
})();
