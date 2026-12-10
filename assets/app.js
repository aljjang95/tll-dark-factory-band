function simulateFactory() {
const modelId = document.getElementById("modelSelect").value;
const fault = Number(document.getElementById("faultSelect").value);
const job = document.getElementById("jobInput").value.trim() || "Build offline clean-container service";
const stages = [
{ id: 1, title: "Deterministic state store", file: "core_store.py", pred: "store_roundtrip_ok" },
{ id: 2, title: "Validation engine", file: "domain_engine.py", pred: "validation_invariants_ok" },
{ id: 3, title: "Offline container service", file: "service_app.py", pred: "offline_container_boot_ok" }
];
const wakes = { driver: 1, planner: 0, builder: 0, checker: 0 }, msgs = [];
const post = (s, m, st, k, c) => { m.forEach(x => wakes[x]++); msgs.push({ seq: msgs.length+1, sender: s, mentions: m, stage_id: st, kind: k, content: c }); };
post("driver", ["planner"], null, "job_created", `@planner Build autonomous app: ${job}`);
stages.forEach(s => {
post("planner", ["builder"], s.id, "stage_assigned", `@builder Stage ${s.id}/3 (${s.title}) -> ${s.file} [${s.pred}]`);
post("builder", ["checker"], s.id, "stage_delivered", `@checker Stage ${s.id} (${s.file}) attempt 1 ready (${modelId}).`);
if (fault === s.id) {
post("checker", ["builder"], s.id, "stage_rejected", `@builder Stage ${s.id} FAIL. Independent assertion failed in ${s.file}. Repair required.`);
post("builder", ["checker"], s.id, "stage_delivered", `@checker Stage ${s.id} (${s.file}) attempt 2 repaired (${modelId}).`);
}
post("checker", ["planner"], s.id, "stage_passed", `@planner Stage ${s.id} PASS. Independent verification passed (${s.pred}) under --network=none.`);
});
post("planner", ["driver"], null, "factory_complete", `@driver All 3/3 stages independently verified (0 human steering).`);
latestExport = { schema: "band.desktop.room.export.v1", model_id: modelId, human_steering_events: 0, clean_container_offline: true, status: "COMPLETED", stages_passed: 3, total_stages: 3, seat_wake_counts: wakes, unmentioned_wakeups: 0, messages: msgs };
Object.keys(wakes).forEach(s => { document.getElementById(`wake-${s}`).textContent = `wakes: ${wakes[s]}`; document.getElementById(`seat-${s}`).classList.add("active"); });
document.getElementById("roomFeed").innerHTML = msgs.map(m => {
const cls = m.kind === "stage_passed" ? "pass" : (m.kind === "stage_rejected" ? "fail" : (m.kind === "factory_complete" ? "done" : ""));
return `<div class="msg ${cls}"><div class="msg-head"><span>#${m.seq} · @${m.sender} → ${m.mentions.map(x=>'@'+x).join(', ')}</span><span>${m.kind}</span></div><div>${m.content}</div></div>`;
}).join("");
}
document.querySelectorAll("[data-preset]").forEach(b => b.addEventListener("click", () => {
const k = b.getAttribute("data-preset");
document.getElementById("mandateBox").value = MANDATES[k];
runLinter(k === "bad" ? "mistakes/task-specific.md" : `mandates/${k}.md`);
}));
document.getElementById("lintBtn").addEventListener("click", () => runLinter());
document.getElementById("runBtn").addEventListener("click", simulateFactory);
document.getElementById("exportBtn").addEventListener("click", () => {
if (!latestExport) simulateFactory();
const a = document.createElement("a");
a.href = URL.createObjectURL(new Blob([JSON.stringify(latestExport, null, 2)], { type: "application/json" }));
a.download = "band_room_run_trace.json"; a.click();
});
document.getElementById("mandateBox").value = MANDATES.planner;
runLinter("mandates/planner.md"); simulateFactory();
