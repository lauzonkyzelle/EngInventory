# PyInstaller spec - folder mode (NOT --onefile). Run from the project root:
#   pyinstaller build/EngInventory.spec --noconfirm
# Output: dist/EngInventory/EngInventory.exe
a = Analysis(['../src/main.py'], pathex=['..'],
             datas=[('../src/db/schema.sql', 'src/db'),
                    ('../src/ui/logo.png', 'src/ui'),
                    ('../assets', 'assets')],
             hiddenimports=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='EngInventory',
          console=False, icon='../assets/icons/app.ico')
coll = COLLECT(exe, a.binaries, a.datas, name='EngInventory')
