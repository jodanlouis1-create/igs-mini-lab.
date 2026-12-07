import csv
import re
import sys
from pathlib import Path

import nh3
from sqlalchemy import Column, Integer, String, create_engine, select
from sqlalchemy.orm import Session, declarative_base

ROOT = Path(__file__).parent
engine = create_engine("sqlite:///" + str(ROOT / "igs.db"))
Base = declarative_base()
SCORES = ["inclusion_score", "growth_score", "economy_score", "community_score"]


class Tract(Base):
    __tablename__ = "tracts"
    census_tract = Column(String(11), primary_key=True)
    inclusion_score = Column(Integer, nullable=False)
    growth_score = Column(Integer, nullable=False)
    economy_score = Column(Integer, nullable=False)
    community_score = Column(Integer, nullable=False)

    def record(self):
        return {key: getattr(self, key) for key in ["census_tract", *SCORES]}


def import_files(paths, db=engine):
    Base.metadata.create_all(db)
    with Session(db) as session, session.begin():
        seen = set(session.scalars(select(Tract.census_tract)))
        added = 0
        for path in paths:
            with open(path, newline="", encoding="utf-8-sig") as source:
                for row in csv.DictReader(source):
                    tract = nh3.clean(row["census_tract"], tags=set()).strip()
                    if not re.fullmatch(r"[0-9]{11}", tract):
                        raise ValueError(f"Invalid tract in {path}: {tract}")
                    if tract in seen:
                        continue
                    scores = {k: int(nh3.clean(row[k], tags=set())) for k in SCORES}
                    if any(value < 0 or value > 100 for value in scores.values()):
                        raise ValueError(f"Score outside 0–100 for {tract}")
                    session.add(Tract(census_tract=tract, **scores))
                    seen.add(tract)
                    added += 1
    return added


if __name__ == "__main__":
    print("Tracts added:", import_files(sys.argv[1:] or [ROOT / "igs_data.csv"]))
