python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm --onefile --noconsole --add-data "ui;ui" --name "YooseeViewer" main.py
