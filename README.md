# Hikari Atlas · 光の地図

Japan drawn only with light, from real scientific data: earthquakes, volcanoes, the 2011 tsunami,
typhoons, Mount Fuji, the rivers, the journeys of Japan's turtles, whales and curlews, the cherry blossom
front, the autumn leaves, the railways and the islands' own lights at night. Every image is a free OLED wallpaper:
every unlit pixel is exactly `#000000`, so OLED screens switch it off.

## Chapters

| Chapter | What it shows | Wallpapers |
|---|---|---|
| 富士山 Mount Fuji and other summits | 10 m contours from above, as a 3D cloud of points and as ridge lines; beside it Kita-dake and Oku-hotaka-dake, the next highest, and Mountains of light, the night lights from Tokyo to Osaka as ridges | 8: Fuji ×3, Kita-dake and Oku-hotaka from the east (along the ranges on the phone) and in ridge lines, Mountains of light |
| 地震 Earthquakes | 30,167 quakes of M4.5+ since 1973, size = magnitude, colour = depth | Japan + 6 regions, the plates in 3D, the Japan Trench and the Nankai Trough in ridge lines, Tōhoku 2011 and Kumamoto 2016 sequences |
| 火山 Volcanoes | 116 volcanoes and their eruptions from the Smithsonian GVP, coloured by time since the last one | 5: Japan, above the sinking plate, the Aso caldera in ridge lines and from the west, eruption stripes since 1600 |
| 津波 Tsunami | The 2011 Tōhoku tsunami simulated from the shallow-water equations, striking Japan's coast (the animation) and crossing the Pacific, and the marks it left on Japan's coast | 3: the Pacific, how high it reached, how far inland on the Sendai plain |
| 台風 Typhoons | 1,951 storms tracked by JMA, 1951 to 2025, coloured by central pressure | 4: all storms, decade by decade, Vera 1959, Hagibis 2019 |
| 川 Rivers | 42,984 river reaches from HydroRIVERS, each as bright as its average flow | 4: Japan, river systems, Kantō, Hokkaido |
| 旅 Journeys | Where Japan's animals go, across the North Pacific: 153 loggerhead turtles' satellite tracks, 587 humpback whales known by their tails, 21 Far Eastern Curlews' GPS tracks | 7: the turtles, one turtle, the turtles' seasons, turtles in the Kuroshio, the whales' journeys, one whale, the curlews |
| 桜 Sakura | The first-bloom front at 102 cities, 1953 to 2018, a map of how much earlier each city now blooms, Kyoto since 812, and stripes for every city | 4 |
| 紅葉 Autumn leaves | The first red maple at 90 JMA cities, 1953 to 2025, and the ginkgo's first yellow; both now come later | 4: the leaf front, ginkgo gold, a map of how much later, stripes |
| 鉄道 Railways | Every line in its official colour, Shinkansen in white | Tokyo, Kansai, Japan |
| 夜 Japan at night | Japan's own lights from NASA's Black Marble 2016, Korea, China and Russia switched off | 3: Japan, the Tōkaidō corridor, light and rivers |

Each wallpaper comes in desktop (3840×2160) and phone (1290×2796) versions.

## The site

Vue 3 + Vite, GSAP for motion, plain WebGL for the front page.

```bash
npm install
npm run dev -- --host        # dev server, also reachable from a phone on the same Wi-Fi
npm run build                # static site in dist/, with sitemap.xml (host must fall back to index.html)
npm run preview -- --host    # serve the built site
npm run sizes                # after replacing wallpaper PNGs: refresh the sizes on the download buttons
```

- **One page, two panes** (`src/App.vue`): a rail (`StationRail.vue`) holds the name and a station
  departure board (発車標, `DepartureBoard.vue`) of every chapter at the left of every page; only
  the pane beside it changes. Pages size themselves against the pane (container queries on `pane`),
  not the window.
- **Subjects** (`SUBJECTS` in `src/sections.js`): the chapters grouped by what they show, Mountains,
  Earthquakes, Water and sky, Seasons, Life. The board lists each subject with its chapters as
  stops; a chapter page shows its subject's chapters as tabs (`SubjectTabs.vue`).
- **Live stage** (`src/components/StageLayer.vue`, `ParticleStage.vue`): two phases. On the front
  page (`HomePage.vue`) the stage is the page: pointing at a board stop shows that chapter's
  animation, rebuilding the same 36,000 points of light (22,000 on phones) into its scene (Fuji is
  real 3D). A chapter can have more scenes (`more`, Mountains has four). The tour plays every scene
  in subject order by itself until touched (`src/station.js`); the arrows, the arrow keys and a
  swipe step through them, and crossing into another subject sends the light out sideways. Phones
  also get a row of subject chips under the stage. On a chapter page the board is plain
  navigation, and the front page reopens on that chapter. Without WebGL the stage shows the
  chapters' still images instead.
- **Languages** (`src/i18n.js`): the whole site in English or Japanese, one at a time, from the
  EN / 日本語 switch (`LangSwitch.vue`) in the rail, or in the header on phones. Interface strings
  live in `i18n.js`; chapter text is in `src/sections.js` (English) and `src/sections.ja.js`
  (Japanese, same fields, wallpaper notes under `notes`). A new chapter needs both.
- **Phones**: the stage sits on top with the board under it; on chapter pages the board moves into
  the header's 目次 button (`IndexMenu.vue`). A new chapter needs its `code`, `kind`, `record`,
  `scene` and `still` in `src/sections.js`, plus its particle scene from `export_particles.py`.
- **Loading screen** (`index.html`): inline HTML/CSS, painted before the app loads, driven by the
  real download progress of the particle data.
- **Chapters** (`src/components/SectionPage.vue`, content in `src/sections.js`): a live animation
  per chapter (`src/components/anim/`), wallpaper gallery, fullscreen viewer, method and sources.
- **Assets** (`public/`): `wallpapers/full` PNG downloads, `wallpapers/preview` and
  `wallpapers/feature` WebP previews, `wallpapers/card` the chapter pages' pictures and tab
  thumbnails (shrunk so thin lines keep their light), `data/` and `particles/` binary data for the animations,
  `video/` the pre-rendered tsunami.
- **Gallery** (`src/components/GalleryPage.vue`, `/gallery`): every wallpaper on one page, pictures
  only, with a Desktop / Phone tab (`?k=phone`) and the fullscreen viewer. Linked from the rail and
  the header's 目次 menu.
- **Chapter pages**: the build writes a copy of `index.html` per chapter and per other page (`fuji.html`,
  `gallery.html`; `SECTIONS` and `PAGES` in `vite.config.js`), so their URLs (`/fuji`) answer 200; any other address answers a real 404
  with `index.html` as the body, and the app shows its "not found" page (`NotFound.vue`).
- **Search engines**: `public/robots.txt` points to `sitemap.xml`, which the build writes from
  `SECTIONS` and `PAGES` (`vite.config.js`). `index.html` holds the canonical link and the JSON-LD; `App.vue`
  updates the title, canonical, `og:url` and description for each chapter. Old `#/fuji` links are
  redirected in `src/router.js`.
- **Download counts** (`src/downloads.js`): each Download button also sends a POST to
  `/dl?f=<file>_<kind>`, which nginx logs to `logs/downloads.log` on the server as the time, that
  id and a visitor code (`nginx.conf`): a scrambled stand-in for the address that changes every day
  and at every container start (`nginx/downloads.js`), so no address is stored.
  `scripts/downloads.sh [YYYY-MM | last-month]` totals it per wallpaper, phone and desktop, once per
  visitor and day; `scripts/downloads-report.sh` emails last month's totals. Right-click, long-press
  and dragging are refused on the wallpaper images (`src/main.js`, `src/styles.css`), so saving
  goes through the buttons.
- **Content-Security-Policy**: written into every page at build (`vite.config.js`), with the hashes
  of `index.html`'s inline script and handlers computed there, so editing them needs no hand update.

## The images (`pipeline/`)

Python 3 with NumPy, SciPy, pandas, Pillow (plus `pyreadr`/`rdata`, `tifffile`, `h5py`,
`scikit-image`, `pyshp`). Run the scripts from inside `pipeline/`: each one writes PNGs to `pipeline/out/`, and
the two `export_*` scripts write the site's data straight into `public/data` and `public/particles`.

| Script | Output | Data |
|---|---|---|
| `render_views.py` | Earthquake views | USGS ComCat CSVs, M4.5+, 1973 to today |
| `quakes_3d.py` | The plates in 3D | the same USGS CSVs |
| `trench_ridges.py` | The Japan Trench: the sea floor off Tōhoku in ridge lines, seen from the south | ETOPO 2022 60 arc-second relief |
| `nankai_ridges.py` | The Nankai Trough: the sea floor off Shikoku and Kii in ridge lines, along the trough and from the sea | ETOPO 2022 60 arc-second relief |
| `sequences.py` (+ `jma_hypo.py`) | Tōhoku 2011 and Kumamoto 2016 sequences | JMA earthquake catalogue, 2011 and 2016 |
| `tsunami.py`, `tsunami_render.py` | Tsunami across the Pacific: the still (Japan lit, epicentre and landfalls labelled) and its unlabelled `tsunami_bare` for the front page's particles; `--info` prints the arrival times | ETOPO1 10 arc-minute relief, Natural Earth (Japan's land) |
| `tsunami_japan.py`, `tsunami_japan_render.py` | The chapter animation: the wave striking Japan in its first 3 hours (simulation about 2 min, frames 2.3 GB in `out/`), then the video, poster and `public/data/tsunami_marks.json` (each frame's time and camera, the labelled places); `--preview` renders a contact sheet, `--info` prints the arrival times | ETOPO 2022 60 arc-second relief, Natural Earth (Japan's land) |
| `tsunami_coast.py` | Tsunami heights and inland reach on the coast | 2011 Tohoku Earthquake Tsunami Joint Survey, HydroRIVERS (land), Natural Earth (shore) |
| `typhoons.py` | Typhoon tracks | JMA RSMC Tokyo best track (`bst_all.txt`) |
| `typhoon_decades.py` | Typhoons decade by decade | the same best track |
| `famous_typhoons.py` | Typhoon Vera (1959) and Hagibis (2019) | the same best track, Natural Earth coastline |
| `fuji.py`, `fuji_points.py` | Fuji from above, in 3D | 30 m elevation model of Fuji |
| `fuji_ridges.py` | Fuji's summit cone in ridge lines (works for any mountain) | the same model |
| `mountains.py` | Kita-dake and Oku-hotaka-dake as layered skylines and ridge lines, looking along the ranges on the phone (`--bare`: the skylines alone from the east, for the front page) | Copernicus DEM GLO-30 |
| `aso_ridges.py` | The Aso caldera in ridge lines from the south-south-west (from the north on the phone) and as layered skylines from the west (from the south on the phone) | Copernicus DEM GLO-30 |
| `night_ridges.py` | Mountains of light: the night lights from Tokyo to Osaka as ridge lines, along the corridor on the phone | NASA Black Marble 2016 tile D1, the rivers.py land mask |
| `sakura.py`, `sakura_map.py` | Sakura front chart and map | JMA first-bloom dates, Natural Earth coastline |
| `sakura_stripes.py` | Sakura stripes | JMA first-bloom dates |
| `kyoto.py` | Kyoto, 1,200 years | Kyoto peak-bloom dates since 812 (Aono et al., via Our World in Data) |
| `volcanoes.py` | Volcano views and eruption stripes (first run fetches and caches `dl/gvp/`) | Smithsonian GVP web service, HydroRIVERS (land), USGS CSVs (plate) |
| `rivers.py` | River views (first run caches Japan's reaches in `dl/hydrorivers/japan.npz`) | HydroRIVERS v1.0 Asia, Natural Earth land |
| `momiji.py` | Autumn leaf front, ginkgo, map and stripes | JMA phenology CSVs (かえで紅葉, いちょう黄葉), sakura station positions |
| `trains.py` | Railway views | 国土数値情報 railway data |
| `night.py` | Japan at night views, and the nightfall layers for the animation | NASA Black Marble 2016 tile D1, the rivers.py land mask |
| `proto/journeys.py` (+ `proto/tracks.py`) | The Journeys chapter: turtle tracks, whale journeys, curlews (the first run fetches and caches `dl/gbif/`) | NMFS Turtle Tracking and Happywhale via the GBIF API, the curlew tracks via the OBIS API, Natural Earth land, the Kuroshio currents |
| `export_web.py`, `export_particles.py` | Data for the site's animations | the renders and datasets above |
| `publish.py` | Copies renders to `public/` and writes the previews and the chapter pages' pictures (`--cards` rewrites them all) | the renders above |
| `og.py` | The share card `public/og.png` (Fuji in ridge lines, 1200×630) | `fuji_ridges.py` |

`common.py` holds the shared idea: light is *added* into a float buffer (never painted over),
blurred into a soft core and a wide glow, tone-mapped with `1 - exp(-x)`, and every unlit pixel is
forced to exactly black.

Raw datasets are not in the repo. Put them under `pipeline/dl/` (ignored by git), or point the
`HIKARI_DL` environment variable at another folder; `common.py` resolves every path from there:

| Path under `dl/` | Used by |
|---|---|
| `geovista-data/assets/rasters/fuji_dem.tif` | `fuji*.py`, and `mountains.py` and `aso_ridges.py`, which import `fuji.py` |
| `copdem/Copernicus_DSM_COG_10_{N35_00_E138_00,N36_00_E137_00}_DEM.tif`, rewritten once to `*_raw.tif` with `gdal_translate -co COMPRESS=NONE` | `mountains.py` |
| `copdem/Copernicus_DSM_COG_10_{N32_00_E130_00,N32_00_E131_00,N33_00_E130_00,N33_00_E131_00}_DEM.tif`, rewritten the same way | `aso_ridges.py` |
| `jma-hypo/h2011`, `h2016` (unzipped yearly files) | `sequences.py` |
| `topo/earth-topography-10arcmin.nc` | `tsunami.py` |
| `topo/etopo2022_60s_japan.nc` (22-47°N, 122-152°E, netCDF-3, 11 MB): `https://oceanwatch.pifsc.noaa.gov/erddap/griddap/ETOPO_2022_v1_60s.nc?z[(22):1:(47)][(122):1:(152)]` | `tsunami_japan.py`, `trench_ridges.py`, `nankai_ridges.py` |
| `tsunami/ttjt_survey_29-Dec-2012_tidecorrected_web.csv` (Shift-JIS) | `tsunami_coast.py` |
| `Typhoon-Search/bst_all.txt` | `typhoons.py`, `export_web.py` |
| `sakura/data/flowering.csv`, `locations.csv` | `sakura*.py` |
| `ne/land10.geojson` | `sakura_map.py`, `rivers.py`, `night.py` |
| `kyoto/kyoto_peak_bloom.csv` | `kyoto.py` |
| `gvp/volcanoes.json`, `eruptions.json`, and `volcanoes_nt.json`, `eruptions_nt.json` for the Northern Territories (fetched by `volcanoes.py`) | `volcanoes.py`, `export_web.py` |
| `hydrorivers/raw/HydroRIVERS_v10_as_shp/` (unzipped Asia shapefile) | `rivers.py`, `export_web.py` |
| `jma-phenology/015.csv`, `013.csv` (JMA 生物季節観測累年値) | `momiji.py`, `export_web.py` |
| `jprailway/data/*.rda` | `trains.py` |
| `blackmarble/BlackMarble_2016_D1_geo_gray.tif` (cut to `japan_2016.png` on first run) | `night.py`, `export_web.py` |

The earthquake CSVs from USGS go in `pipeline/usgs/`.

## Sources

Every image is made from public data. Each provider keeps its own terms; the table gives them as
the providers state them, and the credit to use.

| Data | Provider | Terms | Used for |
|---|---|---|---|
| [ANSS Comprehensive Earthquake Catalog](https://earthquake.usgs.gov/fdsnws/event/1/) | U.S. Geological Survey | Public domain (U.S. Government work) | Earthquakes, Volcanoes (plate) |
| [震源データ, JMA earthquake catalogue](https://www.data.jma.go.jp/eqev/data/bulletin/hypo.html) | Japan Meteorological Agency (気象庁) | [JMA content terms](https://www.jma.go.jp/jma/kishou/info/coment.html), 公共データ利用規約 第1.0版: credit required, edits stated | Tōhoku and Kumamoto sequences |
| [ETOPO1 Global Relief Model](https://doi.org/10.7289/V5C8276M) | NOAA National Centers for Environmental Information | Public domain | Tsunami |
| [ETOPO 2022 Global Relief Model, 60 arc-seconds](https://doi.org/10.25921/fd45-gt74), via [NOAA OceanWatch ERDDAP](https://oceanwatch.pifsc.noaa.gov/erddap/info/ETOPO_2022_v1_60s/index.html) | NOAA National Centers for Environmental Information | Free to use and redistribute, no warranty | Tsunami animation, Earthquakes (the Japan Trench, the Nankai Trough) |
| [Earth topography grid, 10 arc-minutes](https://github.com/fatiando-data/earth-topography-10arcmin) ([doi:10.5281/zenodo.5882203](https://doi.org/10.5281/zenodo.5882203)) | Fatiando a Terra, from ETOPO1 | CC BY 4.0 | Tsunami |
| [Tsunami field survey, release 20121229](https://coastal.jp/ttjt/) | 2011 Tohoku Earthquake Tsunami Joint Survey Group (Mori et al. 2012) | Free to use, citing the group, the site and the release date | Tsunami (coast) |
| [RSMC Tokyo best track data](https://www.jma.go.jp/jma/jma-eng/jma-center/rsmc-hp-pub-eg/besttrack.html) | Japan Meteorological Agency | JMA content terms | Typhoons |
| [Fuji elevation model](https://github.com/bjlittle/geovista-data) | bjlittle/geovista-data | BSD 3-Clause | Mount Fuji |
| [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/) | European Union and ESA, Copernicus programme (TanDEM-X, DLR and Airbus) | Licence for the Copernicus WorldDEM-30: free reproduction, distribution and adaptation, notices below required | Kita-dake, Oku-hotaka-dake, the Aso caldera |
| [HydroRIVERS v1.0](https://www.hydrosheds.org/products/hydrorivers) | WWF, HydroSHEDS (Lehner & Grill 2013) | HydroSHEDS v1 licence agreement: free for non-commercial and commercial use, statement below required | Rivers; the land in Volcanoes, Night and the tsunami coast |
| [さくらの開花日](https://www.data.jma.go.jp/sakura/data/index.html) | Japan Meteorological Agency, compiled by [akg314/sakura](https://github.com/akg314/sakura) | JMA content terms | Sakura |
| [Kyoto peak bloom since 812](https://ourworldindata.org/grapher/date-of-the-peak-cherry-tree-blossom-in-kyoto) | Aono & Kazui (2008), Aono & Saito (2010), Katata (2026), via Our World in Data | CC BY 4.0 (Our World in Data) | Sakura (Kyoto) |
| [生物季節観測累年値](https://www.data.jma.go.jp/sakura/data/download_ruinenchi.html) (かえでの紅葉, いちょうの黄葉) | Japan Meteorological Agency | JMA content terms | Autumn leaves |
| [Volcanoes of the World](https://volcano.si.edu/) | Global Volcanism Program, Smithsonian Institution (accessed October 2026) | Credit required | Volcanoes |
| [阿蘇山, Asosan](https://www.data.jma.go.jp/vois/data/fukuoka/503_Asosan/503_index.html) | Japan Meteorological Agency | Facts cited with credit (size, history, peak heights); the Japanese note follows JMA's wording, as JMA's terms allow with credit | Volcanoes (the Aso caldera) |
| [The 1944 Tonankai and 1946 Nankai earthquakes](https://www.hp1039.jishin.go.jp/eqchreng/7-2-1.htm) | Headquarters for Earthquake Research Promotion (地震調査研究推進本部) | Facts cited (dates, magnitudes), no content reused | Earthquakes (the Nankai Trough) |
| [国土数値情報 鉄道データ](https://nlftp.mlit.go.jp/ksj/) | Ministry of Land, Infrastructure, Transport and Tourism (国土交通省), via [paithiov909/jprailway](https://github.com/paithiov909/jprailway) | MLIT terms (CC BY 4.0 for 2020 and later, 商用可 before); jprailway CC BY 4.0 | Railways |
| [Black Marble 2016](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/) (Suomi NPP VIIRS) | NASA Earth Observatory | NASA imagery, credit requested | Japan at night, Mountains of light |
| [Solar position equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) | NOAA Global Monitoring Laboratory | Public domain | Japan at night (nightfall) |
| [NMFS Turtle Tracking](https://www.gbif.org/dataset/fcd286f9-7e0f-4584-81dd-b50e932fecc7) | NOAA NMFS, published by OBIS-SEAMAP, via GBIF.org | CC BY-NC 4.0 | Journeys (turtles) |
| [Happywhale, Humpback whale in North Pacific Ocean](https://www.gbif.org/dataset/6cb6ab2b-b5ac-4134-9b25-574dcfcbef09) | Happywhale, published by OBIS-SEAMAP, via GBIF.org | CC BY-NC 4.0 | Journeys (whales) |
| [Tracking of Far Eastern Curlew along the EAAF (2017-2021)](https://obis.org/dataset/8e323d59-ae6c-4b62-840e-8f6eb68e40ed) | Morrick et al. (2021), CSIRO IPT, via OBIS | CC BY-NC 4.0 | Journeys (curlews) |
| [Natural Earth](https://www.naturalearthdata.com/) coastline | Natural Earth | Public domain | Coastlines, the land mask |

Credits in the providers' own form:

- **Japan Meteorological Agency:** 出典：気象庁ホームページ. 気象庁の震源データ、台風ベストトラック、
  さくらの開花日、生物季節観測累年値を加工して作成.
- **MLIT:** 「国土数値情報（鉄道データ）」（国土交通省）（https://nlftp.mlit.go.jp/ksj/）をもとに
  Moulin Guillaume 作成・加工.
- **Tsunami survey:** Data are from the 2011 Tohoku Earthquake Tsunami Joint Survey Group, release
  20121229, http://www.coastal.jp/ttjt/.
- **Copernicus DEM:** produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by
  delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
- **Global Volcanism Program:** Global Volcanism Program, Smithsonian Institution, *Volcanoes of the
  World*, https://volcano.si.edu/ (accessed October 2026).
- **HydroSHEDS:** This product Hikari Atlas incorporates data from the HydroSHEDS version 1 database
  which is © World Wildlife Fund, Inc. (2006-2022) and has been used herein under license. WWF has
  not evaluated the data as altered and incorporated within Hikari Atlas, and therefore gives no
  warranty regarding its accuracy, completeness, currency or suitability for any particular
  purpose. Portions of the HydroSHEDS v1 database incorporate data which are the intellectual
  property rights of © USGS (2006-2008), NASA (2000-2005), ESRI (1992-1998), CIAT (2004-2006),
  UNEP-WCMC (1993), WWF (2004), Commonwealth of Australia (2007), and Her Royal Majesty and the
  British Crown and are used under license. The HydroSHEDS v1 database and more information are
  available at https://www.hydrosheds.org.
- **Scientific citations:** Lehner, B., Grill, G. (2013), Global river hydrography and network
  routing, *Hydrological Processes* 27(15): 2171-2186, https://doi.org/10.1002/hyp.9740.
  Lehner, B., Verdin, K., Jarvis, A. (2008), New global hydrography derived from spaceborne
  elevation data, *Eos* 89(10): 93-94. Amante, C., Eakins, B. W. (2009), ETOPO1 1 Arc-Minute
  Global Relief Model, NOAA, https://doi.org/10.7289/V5C8276M. NOAA National Centers for
  Environmental Information (2022), ETOPO 2022 15 Arc-Second Global Relief Model,
  https://doi.org/10.25921/fd45-gt74. Mori, N., Takahashi, T., and The
  2011 Tohoku Earthquake Tsunami Joint Survey Group (2012), Nationwide survey of the 2011 Tohoku
  earthquake tsunami, *Coastal Engineering Journal* 54(1): 1-27,
  https://doi.org/10.1142/S0578563412500015. Morrick, Z. N., Lilleyman, A., Fuller, R. A., et al.
  (2021), Differential population trends align with migratory connectivity in an endangered
  shorebird, *Conservation Science and Practice*, https://doi.org/10.1111/csp2.594.

None of the providers has evaluated or endorsed these images. The tsunami starts from an idealised
seafloor uplift, not the published rupture model, so its wave heights are approximate.

## Credits

- **Idea:** [Blackbody: scientific OLED wallpapers](https://alistair-roberts.co.uk/blackbody) by
  [Alistair Roberts](https://alistair-roberts.co.uk/): black wallpapers rendered in code from real
  scientific data and physics, each with its sources. Hikari Atlas takes that idea to Japan with
  its own data, renders, design and code.
- **Fonts:** [Shippori Mincho](https://fonts.google.com/specimen/Shippori+Mincho),
  [Zen Kaku Gothic New](https://fonts.google.com/specimen/Zen+Kaku+Gothic+New) and
  [IBM Plex Mono](https://fonts.google.com/specimen/IBM+Plex+Mono), all SIL Open Font License,
  served by Google Fonts. Captions on the images use Noto Sans CJK (SIL Open Font License) or the
  system's Hiragino Sans.
- **Libraries:** [Vue](https://vuejs.org/) and [Vue Router](https://router.vuejs.org/) (MIT),
  [GSAP](https://gsap.com/) ([standard no-charge licence](https://gsap.com/standard-license)),
  [Vite](https://vite.dev/) (MIT); in the pipeline NumPy, SciPy, pandas, Pillow, scikit-image,
  h5py, tifffile, rdata and pyshp.

## Licence

Hikari Atlas by [Moulin Guillaume](https://gmmoulin.com).

- **Images, videos and data files** (`public/wallpapers`, `public/video`, `public/data`,
  `public/particles`, and the renders in `pipeline/out/`):
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Share and adapt them freely for
  non-commercial use, crediting "Hikari Atlas by Moulin Guillaume (https://gmmoulin.com), CC BY-NC
  4.0" and keeping the data credits above. See [LICENSE-IMAGES.md](LICENSE-IMAGES.md).
- **Code:** [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0).
  Free to use, modify and share for any non-commercial purpose. See [LICENSE](LICENSE).

For commercial use, ask the author.
