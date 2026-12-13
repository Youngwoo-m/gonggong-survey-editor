# -*- coding: utf-8 -*-
"""개정안 2판 별표 17 표의 지상라이다측량(신설) 행 근거에 개정안 제99조제3항을 더한다 (2026-12-13).

근거 칸이 「지상라이다 지침 제29조」뿐이었다. 그 지침은 공간정보품질관리원 내부 지침이므로
작업규정 안의 위임 근거(개정안 제99조제3항: 작업방법과 성과는 지상라이다 지침에 따름)를 함께 적는다.
신설 행의 다른 근거 표기(「없음(개정안 제150조)」)에 맞추어 괄호로 붙인다.
  - 표 개체 data/objects/reg01/t4316n.xml
  - 2판 별표 17 파일 data/annex/gen/work2/별표17.hwpx (셀 글만 바꾸고 항목 순서와 압축 방식은 그대로)
1판 표(t4316)는 건드리지 아니한다.
기본 실행은 보기만 한다. --write 로 적용. 이미 적용되었으면 멈춘다.
"""
import io, os, sys, zipfile

OLD = "지상라이다 지침 제29조</"
NEW = "지상라이다 지침 제29조(개정안 제99조제3항)</"
XML = "data/objects/reg01/t4316n.xml"
HWPX = "data/annex/gen/work2/별표17.hwpx"


def main():
    write = "--write" in sys.argv
    s = io.open(XML, encoding="utf-8").read()
    z = zipfile.ZipFile(HWPX)
    sec = z.read("Contents/section0.xml").decode("utf-8")
    if NEW in s and NEW in sec:
        print("이미 적용됨, 멈춤")
        return
    assert s.count(OLD) == 1 and sec.count(OLD) == 1, (s.count(OLD), sec.count(OLD))
    print(XML, ":", OLD[:-2], "->", NEW[:-2])
    print(HWPX, ": 같은 셀")
    if not write:
        print("(보기만 함. --write 로 적용)")
        return
    io.open(XML, "w", encoding="utf-8", newline="").write(s.replace(OLD, NEW))
    tmp = HWPX + ".tmp"
    with zipfile.ZipFile(tmp, "w") as out:
        for it in z.infolist():
            data = z.read(it.filename)
            if it.filename == "Contents/section0.xml":
                data = sec.replace(OLD, NEW).encode("utf-8")
            elif it.filename == "Preview/PrvText.txt":
                t = data.decode("utf-8")
                data = t.replace("지상라이다 지침 제29조", "지상라이다 지침 제29조(개정안 제99조제3항)").encode("utf-8")
            out.writestr(it, data, compress_type=it.compress_type)
    z.close()
    os.replace(tmp, HWPX)
    print("적용함")


if __name__ == "__main__":
    main()
