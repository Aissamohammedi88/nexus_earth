#!/usr/bin/env bash
# lancer_nexus_earth.sh — inspecte nexus_earth_live_v3.py puis l'ouvre dans le navigateur
# Usage : bash lancer_nexus_earth.sh [chemin/vers/nexus_earth_live_v3.py]
set -uo pipefail
NOM="nexus_earth_live_v3"
LOG="$HOME/.cache/$NOM.log"; mkdir -p "$HOME/.cache"

echo "== [1/5] Recherche du fichier =="
F="${1:-}"
if [ -z "$F" ]; then
  for d in "$HOME/Téléchargements" "$HOME/Downloads" "$HOME/Bureau" "$HOME/Desktop" "$HOME"; do
    F=$(find "$d" -maxdepth 4 -name "$NOM.py" -not -path '*/.*' 2>/dev/null | head -1); [ -n "$F" ] && break
  done
  [ -z "$F" ] && F=$(find "$HOME" -maxdepth 5 -name "$NOM*.pyc" -not -path '*/.cache/*' 2>/dev/null | head -1)
fi
[ -n "$F" ] && [ -f "$F" ] || { echo "  $NOM.py introuvable. Donne le chemin : bash $0 ~/chemin/$NOM.py"; exit 1; }
F="$(readlink -f "$F")"; DIR="$(dirname "$F")"; cd "$DIR"
echo "  fichier : $F"
case "$F" in *.pyc) SRC=""; echo "  (seulement le .pyc : inspection limitée, Python 3.12 requis)";; *) SRC="$F";; esac
python3 -V

echo "== [2/5] Inspection (lecture seule) =="
MODE=console; PORT=""
if [ -n "$SRC" ]; then
  echo "  imports :"; grep -nE '^\s*(import|from)\s+\w+' "$SRC" | sed 's/^/    /' | head -25
  echo "  indices web :"; grep -nE 'streamlit|gradio|dash|Flask|FastAPI|uvicorn|http\.server|HTTPServer|aiohttp|bottle|webbrowser|\.html|port\s*=|PORT|folium|plotly|pydeck|cesium|leaflet' "$SRC" | sed 's/^/    /' | head -25
  if   grep -qE '^\s*(import|from)\s+streamlit' "$SRC"; then MODE=streamlit
  elif grep -qE 'gradio|Flask|FastAPI|uvicorn|http\.server|HTTPServer|aiohttp|bottle|dash' "$SRC"; then MODE=serveur
  elif grep -qE 'webbrowser|\.html' "$SRC"; then MODE=fichier_html
  fi
  PORT=$(grep -oE '(port\s*=\s*|PORT\s*=\s*|server_port\s*=\s*|:)([0-9]{4,5})\b' "$SRC" | grep -oE '[0-9]{4,5}' | head -1)
  echo "  arguments acceptés :"; grep -nE 'add_argument|sys\.argv' "$SRC" | sed 's/^/    /' | head -10
else
  strings "$F" | grep -qiE 'streamlit' && MODE=streamlit
  strings "$F" | grep -qiE 'HTTPServer|flask|uvicorn|gradio|aiohttp' && [ $MODE = console ] && MODE=serveur
  strings "$F" | grep -qiE 'webbrowser|\.html' && [ $MODE = console ] && MODE=fichier_html
fi
echo "  → mode détecté : $MODE ${PORT:+(port lu dans le code : $PORT)}"

echo "== [3/5] Dépendances =="
PY=python3
if [ -n "$SRC" ]; then
  MANQUE=$(python3 - "$SRC" <<'EOF'
import ast, sys, importlib.util
src = open(sys.argv[1], encoding="utf-8").read()
mods = set()
for n in ast.walk(ast.parse(src)):
    if isinstance(n, ast.Import): mods |= {a.name.split(".")[0] for a in n.names}
    elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0: mods.add(n.module.split(".")[0])
pip = {"cv2": "opencv-python", "PIL": "pillow", "sklearn": "scikit-learn", "yaml": "pyyaml", "bs4": "beautifulsoup4", "dateutil": "python-dateutil"}
print(" ".join(pip.get(m, m) for m in sorted(mods) if m not in sys.stdlib_module_names and importlib.util.find_spec(m) is None))
EOF
)
  if [ -n "$MANQUE" ]; then
    echo "  manquants : $MANQUE"
    V="$DIR/.venv-$NOM"; [ -x "$V/bin/python" ] || python3 -m venv "$V" || { echo "  sudo apt install python3-venv"; exit 1; }
    "$V/bin/pip" install -q $MANQUE || { echo "  installation échouée"; exit 1; }
    PY="$V/bin/python"; echo "  installés dans $V"
  else echo "  aucun module externe manquant"; fi
fi

echo "== [4/5] Lancement =="
avant=$(ss -ltnH 2>/dev/null | awk '{print $4}' | grep -oE '[0-9]+$' | sort -u)
case $MODE in
  streamlit) PORT=${PORT:-8501}; "$PY" -m streamlit run "$F" --server.port "$PORT" --server.headless true >"$LOG" 2>&1 & ;;
  *)         "$PY" "$F" >"$LOG" 2>&1 & ;;
esac
PID=$!; echo "  PID $PID, journal : $LOG"
URL=""
for i in $(seq 1 40); do
  sleep 1
  kill -0 $PID 2>/dev/null || { echo "  le programme s'est arrêté :"; tail -20 "$LOG" | sed 's/^/    /'; break; }
  U=$(grep -oE 'https?://(127\.0\.0\.1|localhost|0\.0\.0\.0)(:[0-9]+)?[^ "]*' "$LOG" | head -1)
  [ -n "$U" ] && { URL="${U/0.0.0.0/127.0.0.1}"; break; }
  N=$(comm -13 <(echo "$avant") <(ss -ltnH 2>/dev/null | awk '{print $4}' | grep -oE '[0-9]+$' | sort -u) | head -1)
  [ -n "$N" ] && { URL="http://127.0.0.1:$N"; break; }
done
if [ -z "$URL" ] && [ $MODE = fichier_html ]; then
  H=$(find "$DIR" -maxdepth 2 -name '*.html' -newer "$F" -mmin -2 2>/dev/null | head -1); [ -n "$H" ] && URL="file://$H"
fi

echo "== [5/5] Navigateur =="
if [ -n "$URL" ]; then
  echo "  ouverture : $URL"; (xdg-open "$URL" >/dev/null 2>&1 &)
  echo "  arrêter : kill $PID"
else
  echo "  aucune adresse web détectée en 40 s (mode $MODE)."
  echo "  derniers messages du programme :"; tail -15 "$LOG" | sed 's/^/    /'
  echo "  → envoie-moi cette sortie complète pour que je regarde le code."
fi
