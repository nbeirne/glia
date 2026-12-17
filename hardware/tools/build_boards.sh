#!/bin/bash
# Rebuild the main board, the panel and the fab outputs.
#
#   tools/build_boards.sh            # reuse the committed routing (kicad/routing/widi-module.ses)
#   tools/build_boards.sh --reroute  # run Freerouting again (needs java and FREEROUTING_JAR)
#
# Needs KiCad 7+ (kicad-cli and its pcbnew Python module). Freerouting 2.0.1 is the version
# this was routed with; 2.1.0 drops vias and nets from its .ses output.
set -euo pipefail
cd "$(dirname "$0")/.."
NET=$(mktemp --suffix .net)
kicad-cli sch export netlist -o "$NET" kicad/widi-module.kicad_sch >/dev/null
SES=kicad/routing/widi-module.ses
if [[ "${1:-}" == "--reroute" ]]; then
  JAR=${FREEROUTING_JAR:?set FREEROUTING_JAR to freerouting-2.0.1.jar}
  python3 tools/gen_pcb.py "$NET"
  for pass in 1 2; do
    java -jar "$JAR" -de kicad/widi-module.dsn -do "$SES.tmp" -mp 40 --gui.enabled=false >/dev/null
    python3 tools/gen_pcb.py "$NET" "$SES.tmp"
  done
  mv "$SES.tmp" "$SES"
fi
python3 tools/gen_pcb.py "$NET" "$SES"
python3 tools/gen_panel.py
python3 tools/export_fab.py
rm -f "$NET"
