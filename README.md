# Code Connection Intelligence
Windows: copy .env.example .env (optional for analysis; required for AI). Set your Gemini key and model. Run python -m pip install -r requirements.txt then python -m uvicorn app:app --host 127.0.0.1 --port 8000. Open http://localhost:8000. Upload source files or ZIP. Use Workflow, Code DNA and AI assistant.
Static analysis only. Python AST and literal frontend references; SQL evidence is pattern matching, not execution. Entry candidates are HTML and Python main guards. Other languages are listed but not deeply parsed. No runtime tracing, React, Docker, or full variable/branch tracking. Do not expose this local server publicly. AI chat sends source to Gemini.

Code Pulse adds edge inspection, type filters, file focus, zoom and playback speed. Static inference only.

Workflow AI: use the integrated assistant below the graph. Gemini key required. Raw source panel and Code DNA navigation removed.
