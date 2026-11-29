#!/usr/bin/env bash
# Downloads the source documents for the policy corpus, once. A file that is
# already here is kept, so re-running only fetches what is missing.
# public/     US federal, Illinois and Colorado material.
# restricted/ third-party terms, copyrighted; kept in the repo as the fixed
#             corpus the evaluation runs are graded against.
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p public/il-admin-code-56-210 restricted
# Apple's curl carries the system certificate chain; the Homebrew or conda one
# cannot reach ilga.gov or law.cornell.edu.
CURL=$(command -v /usr/bin/curl || command -v curl)
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
get() {
  if [ -s "$1" ]; then echo "kept $1"; return; fi
  code=$($CURL -sSL -A "$UA" -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' \
    -H 'Accept-Language: en-US,en;q=0.9' --max-time 120 -o "$1" -w '%{http_code}' "$2")
  echo "$code $1"
}
g=https://www.govinfo.gov/content/pkg
d=https://help.doordash.com/en-us/merchants/article

get public/fda-food-code-2022.pdf https://www.fda.gov/media/164194/download
get public/cfr-21-part117-food-safety-preventive-controls.xml $g/CFR-2024-title21-vol2/xml/CFR-2024-title21-vol2-part117.xml
get public/cfr-29-part531-tips-wage-payments.xml $g/CFR-2024-title29-vol3/xml/CFR-2024-title29-vol3-part531.xml
get public/cfr-29-part570-child-labor.xml $g/CFR-2024-title29-vol3/xml/CFR-2024-title29-vol3-part570.xml
get public/cfr-29-part778-overtime.xml $g/CFR-2024-title29-vol3/xml/CFR-2024-title29-vol3-part778.xml
get public/cfr-29-part785-hours-worked.xml $g/CFR-2024-title29-vol3/xml/CFR-2024-title29-vol3-part785.xml
get public/cfr-47-sec64.1200-text-and-call-consent.xml $g/CFR-2024-title47-vol3/xml/CFR-2024-title47-vol3-sec64-1200.xml

get "public/co-comps-order-39.pdf" "https://cdle.colorado.gov/sites/cdle/files/Adopted%20COMPS%20Order%20%2339%207%20CCR%201103-1%20%5Baccessible%5D.pdf"

# 56 Ill. Adm. Code 210, the Minimum Wage Law rules, one page per section on
# ilga.gov. The page name is the subpart letter and the section number times
# ten, five digits wide: 210.110 in Subpart A is 056002100A01100R.html.
il=https://ilga.gov/commission/jcar/admincode/056/056002100
for entry in A:100,110,115,120,125,130,140,150,160 B:200 C:300 D:400,410,420,430,440 \
             E:500,510 F:600,610,620,630,640 G:700,710,720,730,740,750 H:800,810,820 \
             I:900,910,920,925,930,940,950,960,970 J:1000,1010,1020,1030,1040,1050; do
  sub=${entry%%:*}
  for n in $(echo "${entry#*:}" | tr , " "); do
    get "public/il-admin-code-56-210/210.$n.html" "$il$sub$(printf '%05d' $((n * 10)))R.html"
  done
done

get restricted/doordash-merchant-terms-s1-11.html $d/merchant-terms-of-service-us-english-section-1-11
get restricted/doordash-merchant-terms-s12-25.html $d/merchant-terms-of-service-us-english-section-12-25
get restricted/doordash-storefront-terms.html $d/storefront-merchant-terms-of-service-us-ca-au-english
get restricted/doordash-drive-addendum.html $d/merchant-terms-of-service-us-english-drive
get restricted/doordash-self-delivery-addendum.html $d/merchant-terms-of-service-us-english-self-delivery-addendum
get restricted/uber-eats-merchant-terms.html "https://www.uber.com/legal/en/document/?name=uber-eats-merchant-terms-and-conditions&country=united-states&lang=en"
get restricted/grubhub-restaurant-terms.html https://get.grubhub.com/legal/restaurant-terms/
get restricted/square-general-terms.html https://squareup.com/us/en/legal/general/ua
get restricted/square-payment-terms.html https://squareup.com/us/en/legal/general/payment
get restricted/ctia-messaging-principles.pdf https://api.ctia.org/wp-content/uploads/2023/05/230523-CTIA-Messaging-Principles-and-Best-Practices-FINAL.pdf
