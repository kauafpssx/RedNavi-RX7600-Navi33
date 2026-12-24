#!/bin/bash
set -u
BASE="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$BASE/Logs/ABI-$STAMP"
mkdir -p "$OUT" || { echo 'ERRO: não foi possível gravar logs no pendrive.'; exit 1; }
exec > >(tee "$OUT/execucao.log") 2>&1
echo 'RedNavi RX 7600 — verificação somente leitura'
echo "Relatório: $OUT"
echo
sw_vers > "$OUT/macOS.txt" 2>&1
uname -a > "$OUT/kernel.txt" 2>&1
sysctl kern.osrelease kern.osversion hw.model > "$OUT/versoes-kernel.txt" 2>&1
csrutil status > "$OUT/sip.txt" 2>&1
system_profiler SPDisplaysDataType > "$OUT/gpu-display.txt" 2>&1
kmutil showloaded > "$OUT/kexts-carregados.txt" 2>&1
ioreg -l -w0 -p IOService -n 'GFX0' > "$OUT/pci-gfx0.txt" 2>&1 || true
ioreg -l -w0 -p IOService | grep -i -C 8 -E '7480|1002|display' > "$OUT/pci-gpu-matches.txt" 2>&1 || true
log show --last boot --style syslog --predicate 'eventMessage CONTAINS[c] "RedNaviProbeDiag"' > "$OUT/rednavi-diagnostic-log.txt" 2>&1 || true
dmesg 2>/dev/null | grep -i -E 'RedNavi|probe' > "$OUT/rednavi-dmesg.txt" || true
ioreg -r -c RedNaviProbe -l -w0 > "$OUT/rednavi-probe.txt" 2>&1
ioreg -l -w0 -p IOService | grep -i -C 4 'RedNavi' > "$OUT/rednavi-ioreg.txt" 2>&1 || true
nvram rednavi-trace > "$OUT/rednavi-trace.txt" 2>&1 || true
nvram rednavi-trace-prev > "$OUT/rednavi-trace-prev.txt" 2>&1 || true
nvram -p | grep -i 'rednavi' > "$OUT/rednavi-nvram-all.txt" 2>&1 || true
ioreg -r -c IOAccelerator -l -w0 > "$OUT/ioaccelerator.txt" 2>&1
for K in RedNavi RedNaviFB RedNaviAccel RedNaviAccel2; do
  /usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$BASE/Componentes/Kexts/$K.kext/Contents/Info.plist" >> "$OUT/pacote-kexts.txt" 2>&1
done
KC=/System/Library/KernelCollections/SystemKernelExtensions.kc
if [ -f "$KC" ]; then
  shasum -a 256 "$KC" > "$OUT/system-kernel-collection.sha256" 2>&1
  nm -gU -arch x86_64 "$KC" 2> "$OUT/nm-erros.txt" | grep -E 'IOAccel|IOGraphicsAccelerator2' > "$OUT/ioaccelerator-simbolos.txt" || true
fi
echo "Versão: $(sw_vers -productVersion 2>/dev/null) / build $(sw_vers -buildVersion 2>/dev/null) / Darwin $(uname -r)"
echo "SIP: $(tr '\n' ' ' < "$OUT/sip.txt")"
echo
if [ "$(sw_vers -buildVersion 2>/dev/null)" != '25G450' ] || [ "$(uname -r)" != '25.6.0' ]; then
  echo 'BLOQUEIO: este pacote foi preparado para Tahoe 25G450 / Darwin 25.6.0.' | tee "$OUT/RESULTADO.txt"
  exit 2
fi
if [ ! -s "$OUT/ioaccelerator-simbolos.txt" ]; then
  echo 'ATENÇÃO: os símbolos do IOAcceleratorFamily2 não puderam ser extraídos; consulte nm-erros.txt.' | tee "$OUT/RESULTADO.txt"
else
  echo 'COLETA CONCLUÍDA: símbolos e hash da coleção salvos. Layout/offsets da ABI ainda exigem validação especializada.' | tee "$OUT/RESULTADO.txt"
fi
echo 'Leve a pasta ABI-* ao Windows para análise. Nenhuma configuração foi alterada.'
