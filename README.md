# 📊 CSV Price Updater

Aplikacja Windows do automatycznej aktualizacji cen w plikach CSV.

## Funkcje

- **Automatyczne rozpoznawanie separatora** CSV (`;`, `,`, `\t`, `|`)
- **Rozpoznawanie formatu cen** — obsługuje zarówno `1234,56` jak i `1234.56`
- **Wykrywanie kodowania** pliku (UTF-8, Windows-1250, ISO-8859-2, itd.)
- **Podnoszenie cen o X%** (domyślnie 5%)
- **Zaokrąglanie do końcówki 99 zł** — np. 1835,40 → 1899 zł
- **Podgląd zmian** przed zapisem
- **Wybór kolumny** z cenami z listy
- **Zapis do nowego pliku** z suffixem `_nowe-ceny.csv`

## Instalacja i uruchomienie

### Opcja 1: Gotowy plik .exe (Windows)
1. Przejdź do zakładki **Actions** na GitHubie
2. Kliknij ostatni workflow **Build Windows EXE**
3. Pobierz artefakt `CSV_Price_Updater`
4. Uruchom plik `CSV_Price_Updater.exe`

### Opcja 2: Z kodu źródłowego (Python 3.9+)
```bash
pip install -r requirements.txt
python main.py
```

## Jak to działa

1. **Wczytaj plik CSV** — kliknij „Przeglądaj" i wybierz plik
2. **Wybierz kolumnę z cenami** — z rozwijanej listy
3. **Sprawdź podgląd** — tabela pokaże oryginalne i nowe ceny
4. **Zapisz** — kliknij „Zapisz nowe ceny"

### Algorytm zaokrąglania

```
Cena oryginalna:  1748,00 zł
+ 5%:             1835,40 zł
→ końcówka 99:    1899,00 zł
```

Cena jest zawsze zaokrąglana **w górę** do najbliższej kwoty kończącej się na **99 zł**.

## Licencja

MIT
