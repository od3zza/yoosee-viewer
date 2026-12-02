python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm --onedir --noconsole --add-data "go2rtc_win64.exe;." --add-data "ui;ui" --name "YooseeViewer" main.py
