from flask import Flask, render_template, request, flash
import subprocess

app = Flask(__name__)
app.secret_key = "supersecretkey" # Required for flash messages

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        pc_name = request.form['pc_name']
        folder_path = request.form['folder_path']
        share_name = request.form['share_name']

        # Construct the PsExec command
        # mkdir creates the folder; net share shares it
        cmd = [
            'psexec', f'\\\\{pc_name}', 
            'cmd', '/c', 
            f'mkdir {folder_path} && net share {share_name}={folder_path} /grant:everyone,full'
        ]

        try:
            # Execute the command
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            flash(f"Success! Folder created and shared on {pc_name}", "success")
        except subprocess.CalledProcessError as e:
            flash(f"Error: {e.stderr}", "danger")

    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)