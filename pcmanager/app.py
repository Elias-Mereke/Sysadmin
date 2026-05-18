from flask import Flask, render_template, jsonify, request
import subprocess
import os
import time

app = Flask(__name__)

# Directory setup
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PSEXEC_PATH = os.path.join(BASE_DIR, 'pstools', 'psexec.exe')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
SCREEN_DIR = os.path.join(BASE_DIR, 'static', 'screenshots')

for folder in [UPLOAD_FOLDER, SCREEN_DIR]:
    if not os.path.exists(folder): os.makedirs(folder)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ping', methods=['POST'])
def ping_pc():
    host = request.get_json().get('hostname')
    res = subprocess.call(['ping', '-n', '1', '-w', '500', host], stdout=subprocess.DEVNULL)
    return jsonify({"status": "online" if res == 0 else "offline"})

@app.route('/sysinfo', methods=['POST'])
def sys_info():
    host = request.get_json().get('hostname')
    try:
        cmd = f"wmic /node:{host} OS get Caption,OSArchitecture /value && wmic /node:{host} ComputerSystem get TotalPhysicalMemory /value"
        output = subprocess.check_output(cmd, shell=True, universal_newlines=True)
        return jsonify({"status": "success", "info": output.strip()})
    except:
        return jsonify({"status": "error", "message": "Access Denied / RPC Error"})

@app.route('/screenshot', methods=['POST'])
def take_screenshot():
    host = request.get_json().get('hostname')
    fname = f"screen_{int(time.time())}.png"
    local_path = os.path.join(SCREEN_DIR, fname)
    try:
        ps_cmd = "[Reflection.Assembly]::LoadWithPartialName('System.Drawing'); [Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms'); $screen = [Windows.Forms.Screen]::PrimaryScreen; $bitmap = New-Object Drawing.Bitmap($screen.Bounds.Width, $screen.Bounds.Height); $graphics = [Drawing.Graphics]::FromImage($bitmap); $graphics.CopyFromScreen($screen.Bounds.X, $screen.Bounds.Y, 0, 0, $bitmap.Size); $bitmap.Save('C:\\Windows\\temp_screen.png');"
        subprocess.run([PSEXEC_PATH, f"\\\\{host}", "-i", "1", "-s", "powershell", "-Command", ps_cmd], check=True)
        subprocess.run(['copy', f"\\\\{host}\\ADMIN$\\temp_screen.png", local_path], shell=True, check=True)
        return jsonify({"status": "success", "url": f"/static/screenshots/{fname}"})
    except:
        return jsonify({"status": "error", "message": "Screenshot failed (Check Session)"})

@app.route('/install_upload', methods=['POST'])
def install_upload():
    host = request.form.get('hostname')
    args = request.form.get('args', '/S')
    file = request.files.get('file')
    if not host or not file: return jsonify({"status": "error", "message": "Missing Host/File"})
    
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)
    try:
        cmd = [PSEXEC_PATH, f"\\\\{host}", "-c", "-f", "-s", "-d", "/accepteula", file_path, args]
        subprocess.Popen(cmd, shell=True)
        return jsonify({"status": "success", "message": f"Pushing {file.filename} to {host}..."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/get_processes', methods=['POST'])
def get_processes():
    host = request.get_json().get('hostname')
    try:
        output = subprocess.check_output(['tasklist', '/S', host, '/NH', '/FO', 'CSV'], universal_newlines=True)
        lines = [line.replace('"', '') for line in output.strip().split('\n')]
        procs = []
        for line in lines:
            parts = line.split(',')
            if len(parts) >= 5:
                mem = parts[4].replace(' K', '').replace(',', '').strip()
                procs.append({'name': parts[0], 'pid': parts[1], 'mem': int(mem) if mem.isdigit() else 0})
        top = sorted(procs, key=lambda x: x['mem'], reverse=True)[:5]
        res = f"{'IMAGE':<18} {'PID':<8} {'RAM':<10}\n" + ("-"*36) + "\n"
        for p in top: res += f"{p['name'][:16]:<18} {p['pid']:<8} {p['mem']:,} K\n"
        return jsonify({"status": "success", "processes": res})
    except: return jsonify({"status": "error", "message": "Process fetch failed"})

@app.route('/kill_proc', methods=['POST'])
def kill_proc():
    data = request.get_json()
    subprocess.Popen([PSEXEC_PATH, f"\\\\{data['hostname']}", "-s", "taskkill", "/PID", data['pid'], "/F"], shell=True)
    return jsonify({"status": "success", "message": f"Kill signal sent for {data['pid']}"})

@app.route('/send_msg', methods=['POST'])
def send_msg():
    data = request.get_json()
    subprocess.Popen([PSEXEC_PATH, f"\\\\{data['hostname']}", "-i", "-s", "-d", "/accepteula", "msg", "*", data['message']], shell=True)
    return jsonify({"status": "success", "message": "Message Dispatched"})

@app.route('/lock', methods=['POST'])
def lock_pc():
    host = request.get_json().get('hostname')
    subprocess.Popen([PSEXEC_PATH, f"\\\\{host}", "-i", "1", "-s", "-d", "/accepteula", "rundll32.exe", "user32.dll,LockWorkStation"], shell=True)
    return jsonify({"status": "success", "message": "Workstation Locked"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)