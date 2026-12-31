#!/bin/zsh
# Downloads the inputs of plano-final.md, certificate checks on. Values are written to files and never shown.
# IBGE prices from March 2026 on go to their own file (depois-de-2026-02.json), so that code before the test never opens them.
set -e
D=~/Downloads/tokens4humanity/guerra-ao-prato/dados
A='Mozilla/5.0 (compatible; research-check)'
S=https://servicodados.ibge.gov.br/api/v3/agregados
get(){ [[ -s $1 ]] && return; curl -sS --fail -g -m 58 -A "$A" -o $1.part "$2" && mv $1.part $1; echo "$(date -u +%FT%TZ) $1 $2" >> $D/final-enderecos.txt }
F=7173,7220,7221,7385,12393,12397,107617,107618,7287,7392,7293,7300,7359
case $1 in
ibge)
 get $D/final-ibge-precos/2012-2019.json "$S/1419/periodos/201201-201912/variaveis/63?localidades=N6[all]|N7[all]&classificacao=315[$F]"
 get $D/final-ibge-precos/2020-2026-02.json "$S/7060/periodos/202001-202602/variaveis/63?localidades=N6[all]|N7[all]&classificacao=315[$F]"
 get $D/final-ibge-precos/depois-de-2026-02.json "$S/7060/periodos/202603-202611/variaveis/63?localidades=N6[all]|N7[all]&classificacao=315[$F]"
 get $D/final-ibge-producao/populacao.json "$S/6579/periodos/2025/variaveis/9324?localidades=N3[all]" ;;
producao)
 get $D/final-ibge-producao/arroz.json "$S/1612/periodos/2024/variaveis/214?localidades=N6[all]&classificacao=81[2692]"
 get $D/final-ibge-producao/cana.json "$S/1612/periodos/2024/variaveis/214?localidades=N6[all]&classificacao=81[2696]"
 get $D/final-ibge-producao/soja.json "$S/1612/periodos/2024/variaveis/214?localidades=N6[all]&classificacao=81[2713]"
 get $D/final-ibge-producao/cafe.json "$S/1613/periodos/2024/variaveis/214?localidades=N6[all]&classificacao=82[2723]" ;;
rebanho)
 get $D/final-ibge-producao/leite.json "$S/74/periodos/2024/variaveis/106?localidades=N6[all]&classificacao=80[2682]"
 get $D/final-ibge-producao/frango.json "$S/3939/periodos/2024/variaveis/105?localidades=N6[all]&classificacao=79[32796]"
 get $D/final-ibge-producao/porco.json "$S/3939/periodos/2024/variaveis/105?localidades=N6[all]&classificacao=79[32794]"
 get $D/final-ibge-producao/boi.json "$S/3939/periodos/2024/variaveis/105?localidades=N6[all]&classificacao=79[2670]" ;;
anp)
 B=https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/shlp/semanal
 get $D/final-anp-brasil/semanal-brasil-desde-2013.xlsx $B/semanal-brasil-desde-2013.xlsx
 get $D/final-anp-estados/semanal-estados-desde-2013.xlsx $B/semanal-estados-desde-2013.xlsx ;;
esac
