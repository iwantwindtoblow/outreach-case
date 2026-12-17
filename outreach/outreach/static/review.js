// Review page actions. Every call returns {ok, message}; the page reloads after a change.
async function act(pid, action, extra) {
  const card = document.getElementById('p' + pid), body = {pid, action, ...(extra || {})};
  if (card) {
    body.comment = card.querySelector('.cm')?.value || '';
    body.subject = card.querySelector('.subj')?.value;
    body.body = card.querySelector('.body')?.value;
    body.recipient = card.querySelector('.rcpt')?.value;
  }
  if (action === 'send' && !confirm('Send this email to ' + body.recipient + ' now?')) return;
  const j = await (await fetch('/api/act', {method: 'POST', body: JSON.stringify(body)})).json();
  toast(j.message || (j.ok ? 'Saved' : 'Error'));
  if (!j.ok) return;
  setTimeout(() => {  // after approving, jump to the card in the Approved list, where its live link is
    if (action !== 'approve') return location.reload();
    if (location.pathname + location.search !== '/?state=approved') return location.assign('/?state=approved#p' + pid);
    location.hash = 'p' + pid; location.reload();
  }, 700);
}

async function post(url, body) {
  const j = await (await fetch(url, {method: 'POST', body: JSON.stringify(body || {})})).json();
  toast(j.message || 'Done');
  if (j.ok) setTimeout(() => location.reload(), 900);
}

function copy(text, what) { navigator.clipboard.writeText(text); toast(what + ' copied'); }

function toast(t) {
  const m = document.querySelector('.msg');
  m.textContent = t; m.style.display = 'block';
  setTimeout(() => m.style.display = 'none', 4000);
}
