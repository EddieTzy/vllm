from pathlib import Path
p=Path('v1.py').read_text().replace('            seen = 0','''            # A damaged length-prefixed NAL unit may not set AV_PKT_FLAG_CORRUPT.
            # Validate packet framing without decoding pixel data.
            check = av.bitstream.BitStreamFilterContext(
                stream.name + "_mp4toannexb", stream
            )
            seen = 0''').replace('                seen += 1','                check.filter(packet)\n                seen += 1')
Path('v2.py').write_text(p)
