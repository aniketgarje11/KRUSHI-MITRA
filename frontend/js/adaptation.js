const API_URL = window.KRUSHI_API_URL || "https://krushi-mitra-backend1.onrender.com";
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[ch]));

async function api(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || data.message || `Request failed (${response.status})`);
  return data;
}
async function init() {
  try { const data = await api("/crops"); $("a_crop").innerHTML = data.crops.map(name => `<option value="${esc(name)}">${esc(name)}</option>`).join(""); }
  catch (error) { alert(`Could not connect to backend: ${error.message}. Check js/config.js and start the API.`); }
}
async function runAdaptability() {
  const input = { location: $("a_location").value || "Not specified", soil_type: $("a_soil").value, ph: Number($("a_ph").value), nitrogen: $("a_n").value, phosphorus: $("a_p").value, potassium: $("a_k").value, water: $("a_water").value, crop: $("a_crop").value, reference_region: $("a_region").value || "Not specified" };
  try {
    const data = await api("/analyze", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(input) });
    $("analysisResult").classList.remove("hidden");
    $("analysisResult").innerHTML = `<div class="section-head"><div><small>PROTOTYPE 1</small><h2>Adaptability Result</h2></div><span class="pill green">${esc(data.status)}</span></div><div class="score-box"><div class="score">${data.score}/100</div><div><b>${esc(data.crop)}</b><p>Reference region: ${esc(data.reference_region)}</p></div></div><h3>Constraints</h3><ul>${(data.constraints.length ? data.constraints : ["No major prototype constraint detected."]).map(item => `<li>${esc(item)}</li>`).join("")}</ul><h3>Recommended Changes</h3><ul>${(data.recommendations.length ? data.recommendations : ["Continue monitoring soil and weather conditions."]).map(item => `<li>${esc(item)}</li>`).join("")}</ul>`;
    const plan = await api("/adaptation-plan", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(input) });
    $("planResult").classList.remove("hidden");
    $("planResult").innerHTML = `<small>PROTOTYPE 2</small><h2>Crop Adaptation Plan</h2><div class="plan-block"><b>🌱 Soil</b><p>pH target: ${esc(plan.soil_plan.ph_target)}</p><p>${esc(plan.soil_plan.drainage)}</p><p>${esc(plan.soil_plan.organic_matter)}</p></div><div class="plan-block"><b>🧪 Nutrients (entered availability)</b><p>N: ${esc(plan.nutrient_plan.nitrogen)} | P: ${esc(plan.nutrient_plan.phosphorus)} | K: ${esc(plan.nutrient_plan.potassium)}</p><p>${esc(plan.nutrient_plan.recommendation)}</p></div><div class="plan-block"><b>💧 Irrigation</b><p>Requirement: ${esc(plan.irrigation_plan.requirement)} | Method: ${esc(plan.irrigation_plan.method)}</p><p>${esc(plan.irrigation_plan.recommendation)}</p></div><h3>📅 Crop Stage Plan</h3>${plan.crop_stage_plan.map(stage => `<div class="plan-block"><b>${esc(stage.stage)}</b><ul>${stage.tasks.map(task => `<li>${esc(task)}</li>`).join("")}</ul></div>`).join("")}`;
  } catch (error) { alert(error.message); }
}
document.addEventListener("DOMContentLoaded", init);
