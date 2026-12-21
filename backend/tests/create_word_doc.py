import os
import zipfile
import html

DOC_HTML = """<html xmlns:o='urn:schemas-microsoft-com:office:office'
xmlns:w='urn:schemas-microsoft-com:office:word'
xmlns='http://www.w3.org/TR/REC-html40'>
<head>
<meta charset="utf-8">
<title>Resilify AI - System Transfer and Execution Guide</title>
<!--[if gte mso 9]>
<xml>
 <w:WordDocument>
  <w:View>Print</w:View>
  <w:Zoom>100</w:Zoom>
  <w:DoNotOptimizeForBrowser/>
 </w:WordDocument>
</xml>
<![endif]-->
<style>
  body {
    font-family: 'Segoe UI', Calibri, Arial, sans-serif;
    font-size: 11pt;
    line-height: 1.6;
    color: #1e293b;
    margin: 36pt;
  }
  h1 {
    font-size: 24pt;
    color: #1e1b4b;
    border-bottom: 3pt solid #4f46e5;
    padding-bottom: 8pt;
    margin-top: 18pt;
    margin-bottom: 12pt;
  }
  h2 {
    font-size: 16pt;
    color: #312e81;
    border-bottom: 1.5pt solid #cbd5e1;
    padding-bottom: 4pt;
    margin-top: 18pt;
    margin-bottom: 8pt;
  }
  h3 {
    font-size: 13pt;
    color: #4338ca;
    margin-top: 14pt;
    margin-bottom: 6pt;
  }
  p, li {
    font-size: 11pt;
    line-height: 1.6;
  }
  code {
    font-family: 'Consolas', 'Courier New', monospace;
    background-color: #f1f5f9;
    padding: 2pt 4pt;
    border-radius: 4pt;
    font-size: 10pt;
    color: #0f172a;
  }
  pre {
    background-color: #0f172a;
    color: #f8fafc;
    padding: 12pt;
    border-radius: 8pt;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 10pt;
    line-height: 1.45;
    white-space: pre-wrap;
    margin-top: 8pt;
    margin-bottom: 12pt;
  }
  table {
    border-collapse: collapse;
    width: 100%;
    margin-top: 10pt;
    margin-bottom: 16pt;
  }
  th {
    background-color: #4f46e5;
    color: #ffffff;
    font-weight: bold;
    text-align: left;
    padding: 8pt 10pt;
    border: 1pt solid #4338ca;
    font-size: 10.5pt;
  }
  td {
    padding: 8pt 10pt;
    border: 1pt solid #cbd5e1;
    font-size: 10.5pt;
  }
  tr:nth-child(even) {
    background-color: #f8fafc;
  }
  .callout {
    background-color: #eef2ff;
    border-left: 4pt solid #4f46e5;
    padding: 10pt 14pt;
    margin: 12pt 0;
    border-radius: 0 6pt 6pt 0;
  }
  .badge {
    display: inline-block;
    padding: 2pt 8pt;
    border-radius: 12pt;
    font-size: 9pt;
    font-weight: bold;
    color: #ffffff;
  }
  .badge-success { background-color: #10b981; }
  .badge-info { background-color: #3b82f6; }
  .badge-warning { background-color: #f59e0b; }
</style>
</head>
<body>

<h1>Resilify AI &bull; Complete System Transfer &amp; Execution Guide</h1>
<p><strong>Project:</strong> AI-Powered Student Digital Wellbeing &amp; Social Media Resilience Assistant<br>
<strong>Degree:</strong> B.Tech Information Technology &bull; Final Year Project<br>
<strong>Scope:</strong> Step-by-step instructions from extracting ZIP archive to running Frontend, Backend, AI Models, and Android Companion on any system.</p>

<div class="callout">
  <strong>Zero-Configuration Database Guarantee:</strong><br>
  The backend includes an automatic, high-resilience local JSON fallback store. Even if MongoDB is <em>not installed</em> on the target computer, the entire application will execute, store data, and calculate metrics without configuration!
</div>

<h2>1. Prerequisites &amp; Software Downloads</h2>
<p>Ensure the following software packages are installed on the target machine:</p>
<table>
  <thead>
    <tr>
      <th>Tool / Runtime</th>
      <th>Recommended Version</th>
      <th>Installation Instructions &amp; Download Links</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Python</strong></td>
      <td>3.10, 3.11, or 3.12</td>
      <td>Download from <a href="https://www.python.org/downloads/">python.org/downloads</a>.<br><strong>CRITICAL:</strong> On Windows, ensure you check the checkbox: <code>[X] Add Python to PATH</code> at the bottom of the installer!</td>
    </tr>
    <tr>
      <td><strong>Node.js &amp; npm</strong></td>
      <td>v18, v20, or v22 LTS</td>
      <td>Download from <a href="https://nodejs.org/">nodejs.org</a> (select recommended LTS installer). npm is included automatically.</td>
    </tr>
    <tr>
      <td><strong>Android Studio</strong><br><em>(Optional)</em></td>
      <td>Hedgehog (2023.1.1) or newer</td>
      <td>Download from <a href="https://developer.android.com/studio">developer.android.com/studio</a>.<br>Only needed if you want to inspect or build the Android companion app from source code.</td>
    </tr>
  </tbody>
</table>

<h2>2. Extracting the ZIP Archive</h2>
<ol>
  <li>Locate your downloaded project archive (e.g., <code>final.zip</code> or <code>resilify-ai.zip</code>).</li>
  <li>Right-click the ZIP archive and select <strong>"Extract All..."</strong>.</li>
  <li>Choose a clean folder destination, for example: <code>C:\Projects\resilify</code> or on Desktop.</li>
  <li>Confirm that the extracted directory contains <code>backend/</code>, <code>frontend/</code>, <code>android-app/</code>, and <code>ml_models/</code>.</li>
</ol>

<h2>3. Setting Up &amp; Launching the Backend</h2>
<p>Open <strong>Terminal 1</strong> (PowerShell on Windows, or Terminal on macOS/Linux):</p>

<h3>Step 3.1: Navigate to the Project Root</h3>
<pre>cd C:\Projects\resilify</pre>

<h3>Step 3.2: Create and Activate Virtual Environment</h3>
<pre># Create virtual environment
python -m venv venv

# Activate in Windows PowerShell:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1

# (Or on Windows Command Prompt / CMD):
# .\venv\Scripts\activate.bat

# (Or on macOS / Linux):
# source venv/bin/activate</pre>
<p><em>(Your terminal prompt will now show <code>(venv)</code> at the beginning).</em></p>

<h3>Step 3.3: Install Backend Dependencies</h3>
<pre>python -m pip install --upgrade pip
pip install -r backend/requirements.txt</pre>

<h3>Step 3.4: Launch the FastAPI Backend Server</h3>
<pre>python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload</pre>
<p>When started, verify by visiting in your browser: <code>http://localhost:8000/docs</code> (Swagger UI with all 25 API endpoints).</p>
<p><strong>Keep Terminal 1 running!</strong></p>

<h2>4. Setting Up &amp; Launching the Frontend</h2>
<p>Open a second terminal window (<strong>Terminal 2</strong>):</p>

<h3>Step 4.1: Navigate to the Frontend Directory</h3>
<pre>cd C:\Projects\resilify\frontend</pre>

<h3>Step 4.2: Install Node Dependencies</h3>
<pre>npm install</pre>

<h3>Step 4.3: Launch Vite Development Server</h3>
<pre>npm run dev</pre>
<p>Your web application is now active at: <code>http://localhost:3000</code></p>
<p><strong>Keep Terminal 2 running!</strong></p>

<h2>5. Pre-Configured Test Credentials</h2>
<p>The application automatically initializes default demo profiles:</p>
<table>
  <thead>
    <tr>
      <th>Account Role</th>
      <th>Email Address</th>
      <th>Password</th>
      <th>Permissions &amp; Capabilities</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Student Account</strong></td>
      <td><code>student@university.edu</code></td>
      <td><code>Student@123</code></td>
      <td>Usage tracker, mobile sync, sentiment analysis, cyberbullying shield, wellbeing score, recommendations, wellness chatbot, and PDF export.</td>
    </tr>
    <tr>
      <td><strong>Admin Account</strong></td>
      <td><code>admin@university.edu</code></td>
      <td><code>Admin@123</code></td>
      <td>Institutional dashboard (<code>/admin</code>), total students enrolled, alert volume metrics, model accuracy monitoring.</td>
    </tr>
  </tbody>
</table>
<p><em>Note: The login page at <code>http://localhost:3000/login</code> provides 1-click evaluator quick-fill buttons.</em></p>

<h2>6. Android Companion Mobile Application (Optional)</h2>
<p>The companion app tracks foreground screen-time and syncs every 15 minutes:</p>
<ol>
  <li>Open <strong>Android Studio</strong> &rarr; click <strong>File &rarr; Open</strong> &rarr; select <code>android-app/</code>.</li>
  <li>Allow Gradle to sync dependencies.</li>
  <li>To run on Android Emulator, default URL is <code>http://10.0.2.2:8000/api/</code>.</li>
  <li>To run on a physical Android phone, connect PC and phone to the same Wi-Fi, run <code>ipconfig</code> to find your PC's IP, and enter <code>http://&lt;YOUR_PC_IP&gt;:8000/api/</code> in the mobile app.</li>
  <li>On the web dashboard at <code>http://localhost:3000/usage</code>, click <strong>"Pair Android Device"</strong> to get a 6-digit code, enter it in the app, and grant Usage Access.</li>
</ol>

<h2>7. Troubleshooting Quick Reference</h2>
<table>
  <thead>
    <tr>
      <th>Issue</th>
      <th>Cause</th>
      <th>Solution</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>running scripts is disabled on this system</code></td>
      <td>PowerShell default execution policy</td>
      <td>Run: <code>Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass</code> then activate venv again.</td>
    </tr>
    <tr>
      <td><code>Address already in use: 8000</code></td>
      <td>Another process occupies port 8000</td>
      <td>Run <code>python -m uvicorn backend.app.main:app --port 8001</code> or terminate existing process.</td>
    </tr>
    <tr>
      <td><code>python / npm not recognized</code></td>
      <td>PATH variable not registered</td>
      <td>Re-install Python with <em>Add Python to PATH</em> checked, or restart terminal.</td>
    </tr>
  </tbody>
</table>

<h2>8. 1-Minute Quick Start Summary</h2>
<pre># Terminal 1: Backend
cd C:\Projects\resilify
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Frontend
cd C:\Projects\resilify\frontend
npm install
npm run dev

# Open Browser: http://localhost:3000
# Login: student@university.edu / Student@123</pre>

<p style="text-align: center; color: #64748b; font-size: 9pt; margin-top: 30pt;">
  &mdash; Resilify AI &bull; B.Tech IT Final Year Academic Project &mdash;
</p>

</body>
</html>
"""

def generate_docs():
    output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../docs"))
    os.makedirs(output_dir, exist_ok=True)

    # 1. Write .doc file (Word HTML Format with Office XML namespace)
    doc_path = os.path.join(output_dir, "PROJECT_SETUP_AND_RUN_GUIDE.doc")
    with open(doc_path, "w", encoding="utf-8") as f:
        f.write(DOC_HTML)
    print(f"Created: {doc_path}")

    # Also write into project root for immediate 1-click access
    root_doc_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../PROJECT_SETUP_AND_RUN_GUIDE.doc"))
    with open(root_doc_path, "w", encoding="utf-8") as f:
        f.write(DOC_HTML)
    print(f"Created root file: {root_doc_path}")

    # 2. Generate genuine .docx OpenXML Document
    docx_path = os.path.join(output_dir, "PROJECT_SETUP_AND_RUN_GUIDE.docx")
    root_docx_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../PROJECT_SETUP_AND_RUN_GUIDE.docx"))

    create_ooxml_docx(docx_path)
    create_ooxml_docx(root_docx_path)
    print(f"Created: {docx_path}")
    print(f"Created root file: {root_docx_path}")

def create_ooxml_docx(target_filepath):
    # Minimal valid OOXML DOCX package
    content_types_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

    rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

    # Structured paragraphs
    paragraphs = [
        ("TITLE", "Resilify AI - System Transfer and Execution Guide"),
        ("SUBTITLE", "B.Tech Information Technology Final Year Project: Complete Setup from ZIP to Execution"),
        ("HEADING1", "1. Overview & Architecture"),
        ("BODY", "Resilify AI is a production-style full-stack digital wellbeing platform with an integrated Android companion application, Machine Learning models for NLP Sentiment Analysis and Cyberbullying Detection, automated screen-time synchronization, and ReportLab PDF reporting."),
        ("BODY", "Note: The backend includes an automated high-resilience local data store. Even if MongoDB is not installed on the new system, the application executes seamlessly using its fallback JSON persistence!"),
        ("HEADING1", "2. Prerequisites & Software Downloads"),
        ("BODY", "1. Python 3.10, 3.11, or 3.12 (Check 'Add Python to PATH' during installation): https://www.python.org/downloads/"),
        ("BODY", "2. Node.js v18, v20, or v22 LTS (npm is bundled): https://nodejs.org/"),
        ("BODY", "3. Android Studio Hedgehog or newer (Optional, only for Android companion build): https://developer.android.com/studio"),
        ("HEADING1", "3. Step-by-Step Backend Execution (Terminal 1)"),
        ("BODY", "Open PowerShell or Command Prompt, navigate to the extracted root folder, and run:"),
        ("CODE", "cd C:\\Projects\\resilify"),
        ("CODE", "python -m venv venv"),
        ("CODE", "Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass"),
        ("CODE", ".\\venv\\Scripts\\Activate.ps1"),
        ("CODE", "python -m pip install --upgrade pip"),
        ("CODE", "pip install -r backend/requirements.txt"),
        ("CODE", "python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload"),
        ("BODY", "Backend API Server will be live at: http://localhost:8000"),
        ("BODY", "Interactive Swagger API Documentation: http://localhost:8000/docs"),
        ("HEADING1", "4. Step-by-Step Frontend Execution (Terminal 2)"),
        ("BODY", "Open a second terminal window, navigate to the frontend folder, and run:"),
        ("CODE", "cd C:\\Projects\\resilify\\frontend"),
        ("CODE", "npm install"),
        ("CODE", "npm run dev"),
        ("BODY", "Web Application will be live at: http://localhost:3000"),
        ("HEADING1", "5. Pre-Configured Test Accounts"),
        ("BODY", "Student Account: student@university.edu / Student@123 (Full digital wellbeing, usage tracking, sentiment, cyberbullying, scoring, recommendations, assistant, and PDF export)"),
        ("BODY", "Admin Account: admin@university.edu / Admin@123 (Institutional overview and platform analytics)"),
        ("BODY", "Tip: The login screen has 1-click buttons to auto-fill credentials instantly."),
        ("HEADING1", "6. Android Mobile Companion App (Optional)"),
        ("BODY", "1. Open Android Studio and choose Open -> select the 'android-app' directory."),
        ("BODY", "2. Allow Gradle to sync dependencies (Room, WorkManager, Retrofit 2)."),
        ("BODY", "3. Set API base URL: http://10.0.2.2:8000/api/ for emulator, or your PC's Wi-Fi IP address for a physical phone."),
        ("BODY", "4. Run 'app' or build APK using: .\\gradlew assembleDebug"),
        ("BODY", "5. On the web dashboard at http://localhost:3000/usage, click 'Pair Android Device', enter the 6-digit code into the mobile app, and grant Usage Access."),
        ("HEADING1", "7. Common Troubleshooting"),
        ("BODY", "PowerShell script disabled: Run 'Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass' then activate venv."),
        ("BODY", "Port 8000 in use: Run uvicorn on another port using '--port 8001'."),
        ("BODY", "Python/npm not recognized: Ensure Python and Node.js are added to your Windows PATH environment variable.")
    ]

    doc_xml_parts = ['''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>''']

    for p_type, text in paragraphs:
        safe_text = html.escape(text)
        if p_type == "TITLE":
            doc_xml_parts.append(f'''
    <w:p>
      <w:pPr>
        <w:jc w:val="center"/>
        <w:spacing w:before="240" w:after="120"/>
      </w:pPr>
      <w:r>
        <w:rPr>
          <w:b/>
          <w:color w:val="1E1B4B"/>
          <w:sz w:val="44"/>
        </w:rPr>
        <w:t>{safe_text}</w:t>
      </w:r>
    </w:p>''')
        elif p_type == "SUBTITLE":
            doc_xml_parts.append(f'''
    <w:p>
      <w:pPr>
        <w:jc w:val="center"/>
        <w:spacing w:before="0" w:after="240"/>
      </w:pPr>
      <w:r>
        <w:rPr>
          <w:i/>
          <w:color w:val="4F46E5"/>
          <w:sz w:val="24"/>
        </w:rPr>
        <w:t>{safe_text}</w:t>
      </w:r>
    </w:p>''')
        elif p_type == "HEADING1":
            doc_xml_parts.append(f'''
    <w:p>
      <w:pPr>
        <w:spacing w:before="360" w:after="120"/>
      </w:pPr>
      <w:r>
        <w:rPr>
          <w:b/>
          <w:color w:val="312E81"/>
          <w:sz w:val="30"/>
        </w:rPr>
        <w:t>{safe_text}</w:t>
      </w:r>
    </w:p>''')
        elif p_type == "CODE":
            doc_xml_parts.append(f'''
    <w:p>
      <w:pPr>
        <w:spacing w:before="60" w:after="60"/>
        <w:ind w:left="360"/>
      </w:pPr>
      <w:r>
        <w:rPr>
          <w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>
          <w:color w:val="0F172A"/>
          <w:sz w:val="20"/>
          <w:highlight w:val="lightGray"/>
        </w:rPr>
        <w:t>{safe_text}</w:t>
      </w:r>
    </w:p>''')
        else: # BODY
            doc_xml_parts.append(f'''
    <w:p>
      <w:pPr>
        <w:spacing w:before="60" w:after="120"/>
      </w:pPr>
      <w:r>
        <w:rPr>
          <w:sz w:val="22"/>
          <w:color w:val="1E293B"/>
        </w:rPr>
        <w:t>{safe_text}</w:t>
      </w:r>
    </w:p>''')

    doc_xml_parts.append('''
    <w:sectPr>
      <w:pgSz w:w="12240" w:h="15840"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/>
    </w:sectPr>
  </w:body>
</w:document>''')

    document_xml = "".join(doc_xml_parts)

    with zipfile.ZipFile(target_filepath, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', content_types_xml)
        z.writestr('_rels/.rels', rels_xml)
        z.writestr('word/document.xml', document_xml)

if __name__ == "__main__":
    generate_docs()
