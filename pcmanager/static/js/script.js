let pulseTimer;
function checkPulse() {
    clearTimeout(pulseTimer);
    pulseTimer = setTimeout(async () => {
        const host = document.getElementById('host').value;
        if (!host) return;
        const res = await fetch('/ping', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({hostname: host})});
        const data = await res.json();
        document.getElementById('pulse').style.background = (data.status === 'online') ? '#28a745' : '#dc3545';
    }, 600);
}

async function doAction(url, type) {
    const host = document.getElementById('host').value;
    const status = document.getElementById('status');
    if (!host) { status.innerText = "Error: Hostname required"; return; }

    status.innerText = "Processing...";
    const body = { 
        hostname: host, 
        message: document.getElementById('msg').value, 
        pid: document.getElementById('pid').value 
    };

    try {
        const response = await fetch(url, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
        const res = await response.json();
        status.innerText = res.message || "Done";

        if (type === 'proc' || type === 'info') {
            const out = document.getElementById('output');
            out.innerText = res.processes || res.info;
            out.style.display = 'block';
            if (type === 'proc') document.getElementById('killRow').style.display = 'flex';
        }
        if (type === 'snap' && res.status === "success") {
            const img = document.getElementById('screenImg');
            img.src = res.url;
            img.style.display = 'block';
        }
    } catch { status.innerText = "Communication Error"; }
}

// DRAG AND DROP LOGIC
const zone = document.getElementById('drop-zone');
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(e => zone.addEventListener(e, x => { x.preventDefault(); x.stopPropagation(); }));
zone.addEventListener('dragover', () => zone.classList.add('hover'));
zone.addEventListener('dragleave', () => zone.classList.remove('hover'));
zone.addEventListener('drop', e => {
    zone.classList.remove('hover');
    const files = e.dataTransfer.files;
    const host = document.getElementById('host').value;
    if (!host || files.length === 0) { alert("Enter hostname and drop a file!"); return; }
    
    const formData = new FormData();
    formData.append('file', files[0]);
    formData.append('hostname', host);
    formData.append('args', document.getElementById('silentArgs').value || '/S');

    document.getElementById('status').innerText = "Uploading Installer...";
    fetch('/install_upload', { method: 'POST', body: formData })
    .then(r => r.json()).then(res => { document.getElementById('status').innerText = res.message; });
});