#!/usr/bin/env python3
"""
Пересборка прошивки LADA EnjoY (не Pro) со сменой акцентного цвета интерфейса.
Открытый формат: модули + файлы .sha.256 (обычная контрольная сумма, без подписи).
Меняется ТОЛЬКО svp.bin (интерфейс), остальные модули копируются без изменений.

Запуск:
    python3 -I repack_enjoy.py <входной 2.7.zip> <выходной .zip> [акцент=#6750A4] [таб=#7F67BE]

Цвета — ровно 7 символов (#RRGGBB), чтобы длина байт не менялась и структура
tar/ELF оставалась нетронутой. Это самый безопасный вид правки.
"""
import sys, zipfile, gzip, hashlib, tarfile, io, os

STOCK_ACCENT = b'#E1511B'   # штатный оранжевый акцент
STOCK_TAB    = b'#CC6600'   # штатный цвет вкладок

def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    accent = (sys.argv[3] if len(sys.argv) > 3 else '#6750A4').encode()
    tab    = (sys.argv[4] if len(sys.argv) > 4 else '#7F67BE').encode()
    for c in (accent, tab):
        assert len(c) == 7 and c[:1] == b'#', f'цвет должен быть #RRGGBB: {c!r}'

    zin = zipfile.ZipFile(src)
    names = zin.namelist()
    assert 'svp.bin' in names, 'в архиве нет svp.bin — это не та прошивка'

    # 1. svp.bin -> tar -> патч цветов -> tar -> svp.bin
    tar = bytearray(gzip.decompress(zin.read('svp.bin')))
    n1 = tar.count(STOCK_ACCENT); tar[:] = tar.replace(STOCK_ACCENT, accent)
    n2 = tar.count(STOCK_TAB);    tar[:] = tar.replace(STOCK_TAB, tab)
    print(f'акцент {STOCK_ACCENT.decode()}->{accent.decode()}: {n1}  |  вкладки {STOCK_TAB.decode()}->{tab.decode()}: {n2}')
    assert n1 > 0, 'штатный акцент не найден — другая версия прошивки, проверьте вручную'

    # контроль: tar цел, libAppHMI.so остаётся валидным ELF, картинки на месте
    t = tarfile.open(fileobj=io.BytesIO(bytes(tar)))
    so = t.extractfile('./lib/rn2/qml/libAppHMI.so').read()
    assert so[:4] == b'\x7fELF' and so.count(b'\x89PNG') == 640, 'повреждён интерфейс'

    svp = gzip.compress(bytes(tar), 6, mtime=0)
    svp_sha = hashlib.sha256(svp).hexdigest()

    # 2. собрать выходной zip: все файлы как в оригинале, svp.* заменить
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_STORED) as zout:
        for nm in names:
            if nm == 'svp.bin':
                zout.writestr('svp.bin', svp)
            elif nm == 'svp.bin.sha.256':
                zout.writestr('svp.bin.sha.256', f'{svp_sha}  svp.bin\n')
            else:
                zout.writestr(nm, zin.read(nm))  # байт в байт как в стоке
    print('готово:', dst)
    print('новый sha svp.bin:', svp_sha)

if __name__ == '__main__':
    main()
