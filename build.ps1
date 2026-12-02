python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm --onedir --noconsole --collect-all pythonnet --collect-all clr_loader --collect-all webview --add-data "ui;ui" --name "YooseeViewer" main.py
