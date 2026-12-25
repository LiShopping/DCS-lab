"""Package the standalone HTML without host paths or timestamps."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parents[3] / "renders/renewal-v02"
player = root / "renewal-v02.html"
archive = player.with_suffix(".zip")
data = player.read_bytes()
assert data.count(b"data:image/jpeg;base64,") == 481
entry = ZipInfo(player.name)
entry.create_system = 0
entry.external_attr = 0x20
with ZipFile(archive, "x") as z:
    z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
with ZipFile(archive) as z:
    assert z.namelist() == [player.name] and z.read(player.name) == data
for f in (archive, player):
    print(f.name, f.stat().st_size, sha256(f.read_bytes()).hexdigest())
