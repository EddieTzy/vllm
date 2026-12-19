from pathlib import Path
s=Path('client.py').read_text().replace("random.Random(123).shuffle(fs)","fs=[f for f in fs if f.endswith('.mp4')];random.Random(int(__import__('sys').argv[1])).shuffle(fs)").replace("['A0','B1','B2','A3']","['B1','A0','A3','B2'] if int(__import__('sys').argv[1]) % 2 == 0 else ['A0','B1','B2','A3']")
exec(s)
