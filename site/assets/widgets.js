// 课程里的互动演示。用法：在课程 HTML 里写 <div data-widget="名称"></div>
window.WIDGETS = {
  // 0-1：同一个问题，聊天机器人和 Agent 的不同表现
  "agent-loop"(el) {
    const RUNS = {
      chat: [
        ["obs", "用户", "订单 A1024 为什么还没发货？"],
        ["think", "回答", "很抱歉给您带来不便。订单未发货通常有几种原因：库存不足、支付未完成、地址有误。建议您联系客服查询。"]
      ],
      agent: [
        ["obs", "用户", "订单 A1024 为什么还没发货？"],
        ["think", "思考", "要回答这个问题，我得先知道订单现在是什么状态。"],
        ["act", "行动", "<code>query_order(order_id=\"A1024\")</code>"],
        ["obs", "观察", "<code>{\"paid\": true, \"status\": \"待出库\", \"sku\": \"KB-87\", \"qty\": 2}</code>"],
        ["think", "思考", "已付款，卡在出库。可能缺货，查一下这个商品的库存。"],
        ["act", "行动", "<code>query_stock(sku=\"KB-87\")</code>"],
        ["obs", "观察", "<code>{\"available\": 0, \"next_arrival\": \"周四\"}</code>"],
        ["think", "回答", "订单 A1024 已付款，但商品 KB-87 目前缺货，周四到货后会安排出库。需要我帮您换成同款有货的型号吗？"]
      ]
    };
    let mode = "agent", shown = 1;
    el.className = "widget";
    el.innerHTML = `<div class="widget-head"><p>同一个问题，看两种程序怎么处理</p>
      <div class="seg"><button type="button" data-m="chat">聊天机器人</button><button type="button" data-m="agent">Agent</button></div></div>
      <div class="widget-body" aria-live="polite"></div>
      <div class="widget-controls"><button type="button" class="btn btn-main" data-next>下一步</button><button type="button" class="btn" data-reset>重来</button><span data-count></span></div>`;
    const draw = () => {
      const run = RUNS[mode];
      el.querySelector(".widget-body").innerHTML = run.slice(0, shown)
        .map(([k, label, text]) => `<div class="step s-${k}"><b>${label}</b><p>${text}</p></div>`).join("");
      el.querySelectorAll("[data-m]").forEach(b => b.setAttribute("aria-pressed", b.dataset.m === mode));
      el.querySelector("[data-next]").disabled = shown >= run.length;
      el.querySelector("[data-count]").textContent = `第 ${shown} 步，共 ${run.length} 步`;
    };
    el.addEventListener("click", e => {
      const b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.m) { mode = b.dataset.m; shown = 1; }
      else if ("next" in b.dataset) shown++;
      else shown = 1;
      draw();
    });
    draw();
  },

  // 5-1：回答几个问题，得到结构建议
  "chooser"(el) {
    const QUESTIONS = [
      ["一次模型调用（配合资料或示例）就能做好吗？", "single"],
      ["步骤能事先写清楚吗？", "workflow"],
      ["走错了能发现，并且能挽回吗？", null],
      ["结果的价值，值得多花几倍的时间和费用吗？", null]
    ];
    const RESULTS = {
      single: ["一次调用就够了", "把提示词和资料准备好，加上结构化输出和校验。先上线，再看哪里不够。"],
      workflow: ["用工作流", "步骤写在代码里，模型只负责其中需要理解语言的几步。稳定，容易测试，费用好预估。"],
      guard: ["先不要放手", "走错了发现不了，或者挽回不了，就不该让它自己决定。改成工作流，或者让它只给建议，由人来执行。"],
      cheap: ["把范围缩小，改用工作流", "价值撑不起成本。挑出最常见的几种情况写成固定流程，其余转人工。"],
      agent: ["适合用 Agent", "路径无法预先确定，风险可控，也值得投入。记得加上步数上限、审批和评测。"]
    };
    let answers = [];
    const result = () => {
      if (answers[0] === true) return "single";
      if (answers[1] === true) return "workflow";
      if (answers[2] === false) return "guard";
      if (answers[3] === false) return "cheap";
      return answers.length === 4 ? "agent" : null;
    };
    el.className = "widget";
    el.innerHTML = `<div class="widget-head"><p>想一个你手上的任务，依次回答</p></div><div class="widget-body" aria-live="polite"></div><div class="widget-controls"></div>`;
    const draw = () => {
      const r = result(), n = answers.length;
      el.querySelector(".widget-body").innerHTML = answers.map((a, i) => `<div class="step step-wide s-think"><b>${a ? "是" : "否"}</b><p>${QUESTIONS[i][0]}</p></div>`).join("")
        + (r ? `<div class="step step-wide s-obs"><b>建议</b><p><strong>${RESULTS[r][0]}</strong><br>${RESULTS[r][1]}</p></div>` : `<div class="step step-wide s-act"><b>第 ${n + 1} 问</b><p>${QUESTIONS[n][0]}</p></div>`);
      el.querySelector(".widget-controls").innerHTML = r
        ? `<button type="button" class="btn" data-v="reset">重来</button>`
        : `<button type="button" class="btn btn-main" data-v="yes">是</button><button type="button" class="btn" data-v="no">否</button>${n ? '<button type="button" class="btn" data-v="back">上一问</button>' : ""}`;
    };
    el.querySelector(".widget-controls").addEventListener("click", e => {
      const v = e.target.closest("[data-v]")?.dataset.v;
      if (!v) return;
      if (v === "reset") answers = [];
      else if (v === "back") answers.pop();
      else answers.push(v === "yes");
      draw();
    });
    draw();
  },

  // 10-4：容量与成本估算。所有数字都由使用者自己填，单价只是占位
  "cost-calculator"(el) {
    const FIELDS = [
      ["talks", "每天的对话数", 20000], ["turns", "每次对话的提问数", 4], ["calls", "每个提问调用模型的次数", 2.5],
      ["input", "每次调用的输入 token", 4000], ["output", "每次调用的输出 token", 250], ["cached", "输入命中缓存的比例（%）", 50],
      ["priceIn", "输入单价（元/百万 token）", 2], ["priceHit", "命中缓存的单价", 0.4], ["priceOut", "输出单价", 8],
      ["peak", "最忙的一小时占全天（%）", 15], ["seconds", "每次调用的用时（秒）", 5]];
    el.className = "widget";
    el.innerHTML = `<div class="widget-head"><p>改一改数字，看哪一项影响最大。单价是示例，请换成你所用模型的价格</p></div>
      <div class="widget-body calc">${FIELDS.map(([k, name, v]) => `<label>${name}<input type="number" min="0" step="any" name="${k}" value="${v}"></label>`).join("")}</div>
      <div class="widget-body" data-out aria-live="polite"></div>
      <div class="widget-controls"><button type="button" class="btn" data-reset>恢复默认</button></div>`;
    const n = (x, d = 0) => x.toLocaleString("zh-CN", { maximumFractionDigits: d });
    const draw = () => {
      const v = Object.fromEntries(FIELDS.map(([k]) => [k, Math.max(0, +el.querySelector(`[name=${k}]`).value || 0)]));
      const calls = v.talks * v.turns * v.calls, hit = Math.min(100, v.cached) / 100;
      const inCost = calls * v.input * ((1 - hit) * v.priceIn + hit * v.priceHit) / 1e6, outCost = calls * v.output * v.priceOut / 1e6;
      const perSecond = calls * Math.min(100, v.peak) / 100 / 3600;
      const rows = [
        ["每天调用模型", `${n(calls)} 次`],
        ["每天的费用", `${n(inCost + outCost)} 元（输入 ${n(inCost)}，输出 ${n(outCost)}）`],
        ["每月的费用", `${n((inCost + outCost) * 30)} 元`],
        ["每次对话的费用", `${n(v.talks ? (inCost + outCost) / v.talks : 0, 4)} 元`],
        ["高峰时每秒调用", `${n(perSecond, 1)} 次`],
        ["高峰时同时进行", `约 ${n(Math.ceil(perSecond * v.seconds))} 个（每秒次数 × 用时）`],
        ["高峰时每分钟 token", `${n(perSecond * 60 * (v.input + v.output))}（和服务商的限额比较）`]];
      el.querySelector("[data-out]").innerHTML = `<table>${rows.map(([a, b]) => `<tr><th>${a}</th><td>${b}</td></tr>`).join("")}</table>`;
    };
    el.querySelector(".calc").addEventListener("input", draw);
    el.querySelector("[data-reset]").addEventListener("click", () => { FIELDS.forEach(([k, , v]) => el.querySelector(`[name=${k}]`).value = v); draw(); });
    draw();
  },

  // 4-2：把意思变成坐标。二维坐标是手工编的，只为说明道理
  "vector-map"(el) {
    const WORDS = [["退货", 78, 24], ["退款", 86, 36], ["换货", 66, 7], ["发票", 90, 66], ["包邮", 46, 58], ["猫粮", 14, 78], ["狗粮", 22, 88]];
    let current = 0;
    const cos = (a, b) => (a[1] * b[1] + a[2] * b[2]) / (Math.hypot(a[1], a[2]) * Math.hypot(b[1], b[2]));
    el.className = "widget";
    el.innerHTML = `<div class="widget-head"><p>点一个词，看谁和它方向最接近</p></div>
      <div class="widget-body vector-map"><svg viewBox="-4 -4 114 108" role="img" aria-label="七个词在平面上的位置"></svg><div data-rank aria-live="polite"></div></div>
      <div class="widget-controls" data-words></div>`;
    el.querySelector("[data-words]").innerHTML = WORDS.map(([w], i) => `<button type="button" class="btn" data-i="${i}">${w}</button>`).join("");
    const draw = () => {
      const q = WORDS[current];
      el.querySelector("svg").innerHTML = `<path class="axis" d="M0 0V100H106"/>` + WORDS.map((w, i) =>
        `<g class="${i === current ? "on" : ""}"><line x1="0" y1="100" x2="${w[1]}" y2="${100 - w[2]}"/><circle cx="${w[1]}" cy="${100 - w[2]}" r="1.6"/><text x="${w[1] + 2.5}" y="${98.5 - w[2]}">${w[0]}</text></g>`).join("");
      el.querySelector("[data-rank]").innerHTML = WORDS.filter(w => w !== q).map(w => [w[0], cos(q, w)]).sort((a, b) => b[1] - a[1])
        .map(([w, s]) => `<div class="bar-row"><span>${w}</span><div class="bar" style="width:${(s * 100).toFixed(1)}%"></div><span>${s.toFixed(2)}</span></div>`).join("");
      el.querySelectorAll("[data-i]").forEach((b, i) => { b.classList.toggle("btn-main", i === current); b.setAttribute("aria-pressed", i === current); });
    };
    el.querySelector("[data-words]").addEventListener("click", e => {
      const b = e.target.closest("[data-i]");
      if (b) { current = +b.dataset.i; draw(); }
    });
    draw();
  },

  // 2-1：一次工具调用中，消息列表怎样增长、谁在干活
  "tool-flow"(el) {
    const STEPS = [
      ["obs", "你的程序", "把问题和工具说明书发给模型", '{"role": "user", "content": "鼠标 MS-02 还有货吗？"}'],
      ["think", "大模型", "看完说明书，决定要查库存。它只输出请求，没有执行任何东西", '{"role": "assistant", "tool_calls": [{"id": "call_1", "function": {"name": "get_stock", "arguments": "{\\"sku\\": \\"MS-02\\"}"}}]}'],
      ["act", "你的程序", "解析参数，真正调用 get_stock，把结果追加进列表", '{"role": "tool", "tool_call_id": "call_1", "content": "{\\"available\\": 35}"}'],
      ["think", "大模型", "再次收到整个列表，看到结果，组织成回答", '{"role": "assistant", "content": "有货，MS-02 目前还有 35 件。"}']
    ];
    let shown = 1;
    el.className = "widget";
    el.innerHTML = `<div class="widget-head"><p>一次工具调用，两次请求。看消息列表怎样变长</p></div><div class="widget-body" aria-live="polite"></div>
      <div class="widget-controls"><button type="button" class="btn btn-main" data-next>下一步</button><button type="button" class="btn" data-reset>重来</button><span data-count></span></div>`;
    const draw = () => {
      el.querySelector(".widget-body").innerHTML = STEPS.slice(0, shown)
        .map(([k, who, what, msg]) => `<div class="step step-wide s-${k}"><b>${who}</b><p>${what}<br><code>${msg}</code></p></div>`).join("");
      el.querySelector("[data-next]").disabled = shown >= STEPS.length;
      el.querySelector("[data-count]").textContent = `列表里有 ${shown} 条消息`;
    };
    el.querySelector("[data-next]").addEventListener("click", () => { shown++; draw(); });
    el.querySelector("[data-reset]").addEventListener("click", () => { shown = 1; draw(); });
    draw();
  },

  // 1-1：温度怎样改变下一个词的概率
  "temperature"(el) {
    const WORDS = [["火锅", 3.2], ["烧烤", 2.6], ["面条", 2.0], ["沙拉", 0.9], ["键盘", -2.0]];
    let t = 1, picks = [];
    el.className = "widget";
    el.innerHTML = `<div class="widget-head"><p>下班后我们去吃<strong>＿＿</strong></p></div>
      <div class="widget-body" data-bars></div>
      <div class="widget-body"><p class="sampled" aria-live="polite"></p></div>
      <div class="widget-controls"><label>温度 <output>1.0</output><br><input type="range" min="0.1" max="3" step="0.1" value="1"></label>
      <button type="button" class="btn btn-main" data-one>抽 10 次</button></div>`;
    const probs = () => {
      const e = WORDS.map(([, s]) => Math.exp(s / t)), sum = e.reduce((a, b) => a + b, 0);
      return e.map(x => x / sum);
    };
    const draw = () => {
      const p = probs();
      el.querySelector("[data-bars]").innerHTML = WORDS.map(([w], i) =>
        `<div class="bar-row"><span>${w}</span><div class="bar" style="width:${(p[i] * 100).toFixed(1)}%"></div><span>${(p[i] * 100).toFixed(1)}%</span></div>`).join("");
      el.querySelector("output").textContent = t.toFixed(1);
      el.querySelector(".sampled").textContent = picks.length ? "抽到：" + picks.join("、") : "调好温度，点“抽 10 次”看看结果有多分散。";
    };
    el.querySelector("input").addEventListener("input", e => { t = +e.target.value; picks = []; draw(); });
    el.querySelector("[data-one]").addEventListener("click", () => {
      const p = probs();
      picks = Array.from({ length: 10 }, () => {
        let r = Math.random(), i = 0;
        while (i < p.length - 1 && (r -= p[i]) > 0) i++;
        return WORDS[i][0];
      });
      draw();
    });
    draw();
  }
};
