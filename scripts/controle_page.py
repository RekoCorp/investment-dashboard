"""Ouvre la page construite dans un vrai navigateur (sans écran) et écrit dans le journal ce qu'il voit.
Lancé par GitHub après chaque mise à jour : une page cassée se voit tout de suite dans l'onglet Actions."""
import asyncio
import sys
from pathlib import Path

from playwright.async_api import async_playwright

PAGE = Path(__file__).resolve().parents[1] / "site" / "tableau-de-bord-autonome.html"


async def main() -> int:
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        erreurs, bilan = [], {}
        for nom, w, h, mobile in [("ordinateur", 1400, 900, False), ("téléphone", 390, 844, True)]:
            pg = await nav.new_page(viewport={"width": w, "height": h}, is_mobile=mobile)
            pg.on("pageerror", lambda e, n=nom: erreurs.append(f"{n} : {e}"))
            pg.on("console", lambda m, n=nom: erreurs.append(f"{n} : {m.text}") if m.type == "error" else None)
            await pg.goto(PAGE.as_uri())
            await pg.wait_for_timeout(1500)
            sections = await pg.evaluate("[...document.querySelectorAll('section')].map(s => s.querySelector('h2')?.textContent || s.id)")
            demo = await pg.locator(".bandeau").count()
            # faire défiler toute la page et cliquer chaque pays pour que tous les graphiques se dessinent
            for i in range(len(sections)):
                sec = pg.locator("section").nth(i)
                boutons = sec.locator(".puces button")
                n = await boutons.count()
                for j in range(max(n, 1)):
                    if n:
                        await boutons.nth(j).click()
                    y, H = await sec.evaluate("e => [e.offsetTop, e.offsetTop + e.offsetHeight]")
                    while y < H:
                        await pg.evaluate(f"window.scrollTo(0, {y})")
                        await pg.wait_for_timeout(80)
                        y += 600
            graphiques = await pg.locator("canvas").count()
            vides = await pg.locator(".carte.absente").count()
            entete = (await pg.locator("#sous").inner_text()).replace("\n", " ")
            pieds = await pg.locator(".carte .pied").count()
            avec = await pg.locator(".carte .pied .rythme").count()
            tuiles = await pg.locator(".tuile .r").count()
            print(f"[{nom}] rythme affiché : {avec} pieds de graphique sur {pieds} (les autres le disent en texte) · {tuiles} tuiles datées")
            bilan[nom] = (graphiques, vides)
            # mise en page : les lignes du bilan de santé et les cases des cadrans ne doivent pas être écrasées
            # (un style partagé par erreur les réduisait à 14 px de haut, illisibles)
            h = await pg.evaluate("""() => { const v = s => [...document.querySelectorAll(s)].map(e => e.offsetHeight).filter(x => x > 0);
                const a = v('.jauges .jauge'), b = v('.dq'); return [a.length ? Math.min(...a) : null, b.length ? Math.min(...b) : null]; }""")
            print(f"[{nom}] hauteur minimale : ligne du bilan de santé {h[0]} px · case des cadrans {h[1]} px")
            if h[0] is not None and h[0] < 60 or h[1] is not None and h[1] < 60:
                erreurs.append(f"{nom} : mise en page écrasée (ligne du bilan {h[0]} px, case des cadrans {h[1]} px)")
            # boussole des cadrans : chaque point de chaque pays doit donner sa croissance et son inflation au survol
            # (le 23/12/2026, le dernier point avait changé de format et son infobulle était vide)
            g = pg.locator("#vue .zone-graph").first
            if await g.count():
                await g.scroll_into_view_if_needed(); await pg.wait_for_timeout(1200)
                ko = await pg.evaluate("""() => { const g = document.querySelector('#vue .zone-graph'), ec = window.echarts && echarts.getInstanceByDom(g);
                  if (!ec) return ['boussole non dessinée']; const ko = [];
                  ec.getOption().series.forEach((s, i) => { const n = s.data.length - 1;
                    for (const j of new Set([n, Math.max(0, n - 3)])) { ec.dispatchAction({type: 'showTip', seriesIndex: i, dataIndex: j});
                      const tip = [...g.querySelectorAll('div')].filter(d => d.style.position === 'absolute' && d.textContent.includes('croissance')).map(d => d.textContent)[0] || '';
                      if (!/croissance -?\\d/.test(tip) || !/inflation -?\\d/.test(tip) || /undefined|NaN/.test(tip)) ko.push(s.name); } });
                  ec.dispatchAction({type: 'hideTip'}); return [...new Set(ko)]; }""")
                print(f"[{nom}] infobulles de la boussole : {'toutes complètes' if not ko else 'EN DÉFAUT : ' + ', '.join(ko)}")
                if ko:
                    erreurs.append(f"{nom} : infobulles de la boussole vides ({', '.join(ko[:5])})")
            # mon portefeuille (vue d'ensemble) : les poches de chaque période sur les mêmes lignes, dans toutes les colonnes
            ecart = await pg.evaluate("""() => { const cols = [...document.querySelectorAll('#vue .pf-chiffres .pp')].filter(p => p.offsetParent);
                if (cols.length < 3) return null; const hauts = cols.map(c => [...c.querySelectorAll('.pp-l')].map(l => Math.round(l.getBoundingClientRect().top)));
                let max = 0; hauts[0].forEach((h, i) => hauts.forEach(c => { max = Math.max(max, Math.abs((c[i] ?? 1e9) - h)); })); return max; }""")
            print(f"[{nom}] poches du portefeuille : décalage maximal entre colonnes {ecart} px")
            if ecart is None or ecart > 2:
                erreurs.append(f"{nom} : poches du portefeuille mal alignées ({ecart} px)")
            print(f"[{nom}] en-tête : {entete}")
            print(f"[{nom}] sections : {sections}")
            print(f"[{nom}] bandeau données simulées : {'OUI' if demo else 'non'} · graphiques dessinés (dernière fiche ouverte) : {graphiques} · cases vides : {vides}")
            if nom == "ordinateur":
                tuiles = await pg.evaluate("[...document.querySelectorAll('.tuile')].slice(0, 16).map(t => t.innerText.replace(/\\n+/g, ' '))")
                for t in tuiles:
                    print(f"  tuile : {t}")
                sante = await pg.evaluate("[...document.querySelectorAll('table.sante tr.lien')].map(r => r.innerText.replace(/\\t+/g, ' | '))")
                for s in sante:
                    print(f"  santé : {s}")
        await nav.close()
        print("Erreurs JavaScript :", "\n  ".join(erreurs) if erreurs else "aucune")
        vide = [n for n, (g, _) in bilan.items() if g == 0]
        if vide:   # une page sans aucun graphique est cassée, même sans erreur JavaScript visible
            print("PAGE VIDE : aucun graphique dessiné sur", ", ".join(vide))
        return 1 if erreurs or vide or not sections else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
