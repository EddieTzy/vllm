from pathlib import Path
s=Path('regression.py').read_text().replace('for mod in [A,B]:','for mod in [A,B,B,A]:').replace('else:assert np.array_equal(ref[0],arr) and ref[1:]==(src,want,got)','''else:
                assert ref[1:]==(src,want,got)
                changed=np.where((ref[0]!=arr).any(axis=(1,2,3)))[0].tolist()
                print("positions and source indices vs first original",changed,[got[i] for i in changed],got)
                if name=="edit":assert not changed
                else:
                    assert len(arr)==25 and src.total_frames_num==26
                    print('DAMAGED_FRAME_RGB_EQUAL',not changed)''')
exec(s)
