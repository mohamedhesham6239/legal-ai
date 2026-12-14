"""Streamlit AppTest: drives app.py through the real integrated workflow on every case of the sample file.
Run from the project folder:  python test_app.py"""
import sys
import time

from streamlit.testing.v1 import AppTest

app = AppTest.from_file(sys.argv[1] if len(sys.argv) > 1 else "app.py", default_timeout=1500)
started = time.time()
app.run()
assert not app.exception, app.exception
print(f"start: {time.time() - started:.1f}s")
app.button(key="read").click().run()
assert not app.exception, app.exception
options = app.selectbox(key="case").options
print("cases found:", len(options))
failures = []
for option in options:
    app.selectbox(key="case").select(option).run()
    app.button(key="run").click().run()
    if app.exception or app.error:  # st.error is used only for failed workflow steps
        failures.append((option, app.exception, [e.value for e in app.error]))
    status = next((m.value for m in app.markdown if "حالة التحقق من المصادر" in m.value), "")
    print(option[:40], "| tabs:", len(app.tabs), "| status:", status.split("</b>")[0].split(": ")[-1][:40])
print("failures:", failures or "none")
assert not failures
