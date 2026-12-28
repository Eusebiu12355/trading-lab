// Ceasul pentru Telegram: Cloudflare îl pornește după fiecare lumânare de 4h
// (cron "3 0,4,8,12,16,20 * * *", UTC) și el pornește workflow-ul "Semnale de joaca".
// GITHUB_TOKEN este un secret pus în Cloudflare: doar repository-ul trading-lab,
// doar dreptul "Actions: read and write". Nu se scrie niciodată în cod.
const URL_RUN = "https://api.github.com/repos/Eusebiu12355/trading-lab/actions/workflows/semnale.yml/dispatches";

export default {
  async scheduled(event, env) {
    if (!env.GITHUB_TOKEN) throw new Error("Lipsește secretul GITHUB_TOKEN");
    const r = await fetch(URL_RUN, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "User-Agent": "ceas-semnale",
      },
      body: JSON.stringify({ ref: "main", inputs: { quiet: true } }),
    });
    if (!r.ok) throw new Error(`GitHub a refuzat: ${r.status} ${await r.text()}`);
  },
};
