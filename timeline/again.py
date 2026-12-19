from pathlib import Path
src=Path("client.py").read_text()
src=src.replace("random.Random(123).shuffle(fs)","random.Random(int(__import__('sys').argv[1])).shuffle(fs)").replace("for con in [1,4]:","for con in [4]:")
src=src.replace("['A0','B1','B2','A3']","['B1','A0','A3','B2'] if int(__import__('sys').argv[1]) % 2 == 0 else ['A0','B1','B2','A3']")
exec(src)
