# Label Mechanics frontend v0.2

Refaktoryzacja działającego demo v0.1. Dashboard nadal używa danych demonstracyjnych. Routing hash obsługuje historię przeglądarki. Pozostałe moduły są placeholderami. Serwisy API nie są jeszcze podłączone do UI; kontrakty odpowiedzi pozostają unknown do weryfikacji z aktualnym backendem. Lokalny proxy Vite kieruje /api do Django na 127.0.0.1:8000. Produkcyjne cookies, CSRF i hosting wymagają osobnej konfiguracji. Nie zmieniono wersji zależności.

## Uruchomienie
Zatrzymaj Vite, zachowaj kopię frontend, usuń stary katalog src i skopiuj zawartość tego katalogu projektu do frontend. Zachowaj node_modules. Uruchom npm install, npm run build, npm run dev. Nie kopiuj archiwum do repozytorium.
