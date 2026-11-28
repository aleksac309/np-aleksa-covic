"""Demonstracija: tri modela na skupu iris sa istim metrikama."""

from eksperiment import IrisEksperiment
from metrike import izaberi_metrike
from pratioci import KonzolniPratilac


def main() -> None:
    metrike = izaberi_metrike(["tacnost", "f1", "preciznost", "odziv"])
    rezultati = [
        IrisEksperiment(naziv, metrike, pratioci=[KonzolniPratilac()]).pokreni()
        for naziv in ("linearni", "stablo", "knn")
    ]

    print()
    print(f"{'model':<10}" + "".join(f"{m:>12}" for m in metrike))
    for r in rezultati:
        print(f"{r.model:<10}" + "".join(f"{v:>12.4f}" for v in r.metrike.values()))


if __name__ == "__main__":
    main()
