#!/bin/bash
# Rebuild both boards (UI + logic), the panel and the fab outputs.
#
#   tools/build_boards.sh            # reuse the committed routing (kicad/routing/widi-{ui,logic}.ses)
#   tools/build_boards.sh --reroute  # run Freerouting again (needs java and FREEROUTING_JAR)
#
# Needs KiCad 7+ (kicad-cli and its pcbnew Python module). Freerouting 2.0.1 is the version
# this was routed with; 2.1.0 drops vias and nets from its .ses output. Each board is routed
# in two passes: the second pass starts from the first one's result.
set -euo pipefail
cd "$(dirname "$0")/.."
NET=$(mktemp --suffix .net)
kicad-cli sch export netlist -o "$NET" kicad/widi-module.kicad_sch >/dev/null
for B in ui logic; do
  SES=kicad/routing/widi-$B.ses
  if [[ "${1:-}" == "--reroute" ]]; then
    JAR=${FREEROUTING_JAR:?set FREEROUTING_JAR to freerouting-2.0.1.jar}
    python3 tools/gen_pcb.py $B "$NET"
    java -jar "$JAR" -de kicad/widi-$B.dsn -do "$SES.tmp" -mp 60 --gui.enabled=false >/dev/null
    python3 tools/gen_pcb.py $B "$NET" "$SES.tmp"
    java -jar "$JAR" -de kicad/widi-$B.dsn -do "$SES" -mp 60 --gui.enabled=false >/dev/null
    rm -f "$SES.tmp"
  fi
  python3 tools/gen_pcb.py $B "$NET" "$SES"
done
python3 tools/gen_panel.py
python3 tools/export_fab.py
rm -f "$NET"
