#!/usr/bin/env python3
"""يبني timetable.json لتطبيق قطاري من قاعدة البيانات qatari.db.

الاستخدام:
    python3 build_timetable.py qatari.db -o timetable.json
    python3 build_timetable.py qatari.db -o timetable.json --data-version 7

لو مفيش --data-version، السكربت بياخد الرقم اللي في الملف الموجود ويزوّد عليه واحد،
عشان كل نشر يبقى رقمه أكبر من اللي قبله والتطبيق يعرف إن فيه تحديث.
"""
import argparse
import datetime
import json
import os
import sqlite3
import sys

SCHEMA_VERSION = 1


def rows(con, sql, fields):
    out = []
    for row in con.execute(sql):
        item = {}
        for i, name in enumerate(fields):
            item[name] = row[i]
        out.append(item)
    return out


def build(db_path, data_version):
    con = sqlite3.connect(db_path)
    data = {
        "schema_version": SCHEMA_VERSION,
        "data_version": data_version,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "stations": rows(con, "SELECT id, name_ar, name_en, sub_ar, ord FROM stations ORDER BY ord", ["id", "name_ar", "name_en", "sub_ar", "ord"]),
        "trains": rows(con, "SELECT number, type_ar, type_en, note_ar, days, dist_km FROM trains ORDER BY number", ["number", "type_ar", "type_en", "note_ar", "days", "dist_km"]),
        "stops": rows(con, "SELECT train_no, seq, station_id, arr_min, dep_min FROM stops ORDER BY train_no, seq", ["train", "seq", "station_id", "arr_min", "dep_min"]),
        "legs": rows(con, "SELECT train_no, from_id, to_id, dep_min, arr_min FROM legs ORDER BY train_no, from_id, to_id", ["train", "from_id", "to_id", "dep_min", "arr_min"]),
        "classes": rows(con, "SELECT name_ar, ord FROM classes ORDER BY ord", ["name_ar", "ord"]),
    }
    con.close()
    return data


def previous_version(path):
    try:
        with open(path, encoding="utf-8") as f:
            return int(json.load(f).get("data_version", 0))
    except (OSError, ValueError, TypeError):
        return 0


def main():
    ap = argparse.ArgumentParser(description="بناء timetable.json من قاعدة بيانات قطاري")
    ap.add_argument("db", help="مسار qatari.db")
    ap.add_argument("-o", "--out", default="timetable.json", help="ملف الخروج")
    ap.add_argument("--data-version", type=int, default=None, help="رقم إصدار البيانات (افتراضي: السابق + ١)")
    args = ap.parse_args()

    if not os.path.exists(args.db):
        sys.exit("مش لاقي قاعدة البيانات: %s" % args.db)

    version = args.data_version
    if version is None:
        version = previous_version(args.out) + 1

    data = build(args.db, version)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")

    print("%s: schema %d, data %d, %d محطة, %d قطار, %d وقفة, %d مسار, %d درجة" % (
        args.out, data["schema_version"], data["data_version"],
        len(data["stations"]), len(data["trains"]), len(data["stops"]), len(data["legs"]), len(data["classes"])))


if __name__ == "__main__":
    main()
