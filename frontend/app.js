const API = 'http://127.0.0.1:8000';
const engines = ['huashu', 'hyperframes', 'onetake'];
const labels = { huashu: 'Huashu', hyperframes: 'HyperFrames', onetake: 'OneTake' };
const tabs = document.querySelector('#tabs');
const panes = document.querySelector('#panes');

engines.forEach((engine, index) => {
  tabs.insertAdjacentHTML('beforeend', '<button class="tab ' + (index === 0 ? 'active' : '') + '" data-engine="' + engine + '">' + labels[engine] + '<span class="tab-status" id="status-' + engine + '"></span></button>');
  const warning = engine === 'onetake' ? 'Warning: OneTake is non-commercial licensed. Do not use it for company/client commercial work without confirming its license terms.' : labels[engine] + ' runs locally in its own working folder.';
  panes.insertAdjacentHTML('beforeend', '<section class="pane ' + (index === 0 ? 'active' : '') + '" id="pane-' + engine + '"><div class="card"><label for="prompt-' + engine + '">What video do you want to create?</label><textarea id="prompt-' + engine + '" placeholder="Example: Create a premium 10-second product video showing rooftop solar panels on a modern Indian home."></textarea><div class="engine-note ' + (engine === 'onetake' ? 'warning' : '') + '">' + warning + '</div><div class="actions"><button class="generate" data-engine="' + engine + '">Generate</button><span class="status" id="status-text-' + engine + '">Checking engine...</span></div><p class="hint">Your prompt is sent only to the local backend as one protected request value.</p></div><div class="card"><div class="log-title"><h2>Live generation log</h2><span class="status-pill" id="pill-' + engine + '">READY</span></div><div class="logs" id="logs-' + engine + '"><div class="log-line">Waiting for a generation job.</div></div><div class="video-wrap" id="video-' + engine + '"><div class="empty-video">Your MP4 will appear here after generation.</div></div></div></section>');
});

tabs.addEventListener('click', (event) => { const button = event.target.closest('.tab'); if (!button) return; document.querySelectorAll('.tab,.pane').forEach((item) => item.classList.remove('active')); button.classList.add('active'); document.querySelector('#pane-' + button.dataset.engine).classList.add('active'); });
document.querySelectorAll('.generate').forEach((button) => button.addEventListener('click', () => generate(button.dataset.engine)));
document.querySelector('#agent-recommend').addEventListener('click', recommendWithAgent);
document.querySelector('#agent-generate').addEventListener('click', generateWithAgent);

async function loadStatuses() {
  try {
    const response = await fetch(API + '/api/engines');
    const data = await response.json();
    data.engines.forEach((item) => {
      const dot = document.querySelector('#status-' + item.engine);
      dot.className = 'tab-status ' + (item.status === 'installed' ? 'installed' : 'error');
      document.querySelector('#status-text-' + item.engine).textContent = item.status + ': ' + item.detail;
    });
  } catch { engines.forEach((engine) => { document.querySelector('#status-text-' + engine).textContent = 'Backend unavailable'; }); }
}

async function generate(engine) {
  const prompt = document.querySelector('#prompt-' + engine).value.trim();
  const button = document.querySelector('.generate[data-engine="' + engine + '"]');
  if (!prompt) { addLog(engine, 'Please enter a prompt first.'); return; }
  button.disabled = true;
  document.querySelector('#pill-' + engine).textContent = 'RUNNING';
  document.querySelector('#logs-' + engine).innerHTML = '';
  document.querySelector('#video-' + engine).innerHTML = '<div class="empty-video">Rendering locally...</div>';
  try {
    const response = await fetch(API + '/api/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ engine: engine, prompt: prompt }) });
    const job = await response.json();
    if (!response.ok) throw new Error(job.detail || 'Could not start the job.');
    const events = new EventSource(API + '/api/jobs/' + job.job_id + '/events');
    events.onmessage = (event) => addLog(engine, JSON.parse(event.data).message);
    events.addEventListener('complete', (event) => {
      const result = JSON.parse(event.data);
      events.close();
      button.disabled = false;
      document.querySelector('#pill-' + engine).textContent = result.status.toUpperCase();
      if (result.video_url) document.querySelector('#video-' + engine).innerHTML = '<video controls src="' + API + result.video_url + '"></video><p class="small">Saved in backend/output_videos.</p>';
      else addLog(engine, result.error || 'Job ended without an MP4.');
    });
    events.onerror = () => { events.close(); button.disabled = false; addLog(engine, 'The progress connection closed. Check the backend.'); };
  } catch (error) {
    button.disabled = false;
    document.querySelector('#pill-' + engine).textContent = 'ERROR';
    addLog(engine, error.message);
  }
}

function addLog(engine, message) { const logs = document.querySelector('#logs-' + engine); const line = document.createElement('div'); line.className = 'log-line'; line.textContent = message; logs.appendChild(line); logs.scrollTop = logs.scrollHeight; }

async function recommendWithAgent() {
  const prompt = document.querySelector('#agent-prompt').value.trim();
  const result = document.querySelector('#agent-result');
  if (!prompt) { result.textContent = 'Enter a video idea first.'; return; }
  result.textContent = 'Reading the motion skills...';
  try { const response = await fetch(API + '/api/agent/recommend', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: prompt }) }); const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'Recommendation failed.'); result.textContent = data.engine + ' · ' + data.reason; }
  catch (error) { result.textContent = error.message; }
}

async function generateWithAgent() {
  const prompt = document.querySelector('#agent-prompt').value.trim(); const result = document.querySelector('#agent-result'); const button = document.querySelector('#agent-generate');
  if (!prompt) { result.textContent = 'Enter a video idea first.'; return; }
  button.disabled = true; result.textContent = 'Choosing an engine and starting the job...';
  try { const response = await fetch(API + '/api/agent/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: prompt }) }); const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'Agent generation failed.'); result.textContent = data.engine + ' selected · ' + data.reason; document.querySelector('#prompt-' + data.engine).value = prompt; document.querySelector('[data-engine="' + data.engine + '"].tab').click(); connectToJob(data.engine, data.job_id); }
  catch (error) { result.textContent = error.message; }
  finally { button.disabled = false; }
}

function connectToJob(engine, jobId) {
  const button = document.querySelector('.generate[data-engine="' + engine + '"]'); button.disabled = true; document.querySelector('#pill-' + engine).textContent = 'RUNNING'; document.querySelector('#logs-' + engine).innerHTML = ''; document.querySelector('#video-' + engine).innerHTML = '<div class="empty-video">Rendering locally...</div>';
  const events = new EventSource(API + '/api/jobs/' + jobId + '/events'); events.onmessage = (event) => addLog(engine, JSON.parse(event.data).message);
  events.addEventListener('complete', (event) => { const output = JSON.parse(event.data); events.close(); button.disabled = false; document.querySelector('#pill-' + engine).textContent = output.status.toUpperCase(); if (output.video_url) document.querySelector('#video-' + engine).innerHTML = '<video controls src="' + API + output.video_url + '"></video><p class="small">Saved in backend/output_videos.</p>'; else addLog(engine, output.error || 'Job ended without an MP4.'); });
  events.onerror = () => { events.close(); button.disabled = false; addLog(engine, 'The progress connection closed. Check the backend.'); };
}
loadStatuses();
