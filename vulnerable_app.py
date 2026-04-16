from flask import Flask, request, render_template_string
import sqlite3, os

app = Flask(__name__)
DB = 'factory.db'

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS logs
                 (id INTEGER PRIMARY KEY,
                  machine TEXT,
                  operator TEXT,
                  status TEXT)''')
    c.execute("INSERT OR IGNORE INTO logs VALUES (1,'CNC-01','John','Running')")
    c.execute("INSERT OR IGNORE INTO logs VALUES (2,'CNC-02','Sarah','Idle')")
    c.execute("INSERT OR IGNORE INTO logs VALUES (3,'CNC-03','Mike','Running')")
    conn.commit()
    conn.close()

TEMPLATE = '''
<html>
<head><title>NovaMFG Production Dashboard</title></head>
<body>
<h1>NovaMFG Ltd — Production Dashboard</h1>
<form method="GET" action="/search">
    <input type="text" name="q" placeholder="Search machine...">
    <button type="submit">Search</button>
</form>
{% if results %}
<h3>Results:</h3>
<table border="1">
<tr><th>ID</th><th>Machine</th><th>Operator</th><th>Status</th></tr>
{% for r in results %}
<tr><td>{{r[0]}}</td><td>{{r[1]}}</td><td>{{r[2]}}</td><td>{{r[3]}}</td></tr>
{% endfor %}
</table>
{% endif %}
{% if error %}
<p style="color:red">{{ error }}</p>
{% endif %}
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(TEMPLATE)

@app.route('/search')
def search():
    q = request.args.get('q', '')
    results = []
    error = ''
    try:
        conn = sqlite3.connect(DB)
        c = conn.cursor()

        query = f"SELECT * FROM logs WHERE machine='{q}'"
        c.execute(query)
        results = c.fetchall()
        conn.close()
    except Exception as e:
        error = str(e)
    return render_template_string(TEMPLATE, results=results, error=error)


@app.route('/exec')
def execute():
    cmd = request.args.get('cmd', '')
    output = os.popen(cmd).read()
    return f'<pre>{output}</pre>'

if __name__ == '__main__':
    init_db()
    print('NovaMFG Dashboard running on http://0.0.0.0:8000')
    app.run(host='0.0.0.0', port=8000, debug=True)