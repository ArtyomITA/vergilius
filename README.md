<div align="center">

# Vergilius

### An assistant that lives on your computer, reads the world and asks nobody's permission.

An OSINT emergency harness built to spot war movements and crises as they happen, running on my own model, [Liquid Fusion VL 2B](https://huggingface.co/adriandj3/Liquid-Fusion-VL-2B) (model for PC, CPU and smartphone): a live map with military flights, warships, GPS jamming, radio, news, alerts and cameras. The model and your conversations stay on your machine.

by **[Adrian Ciprian Iancu](https://www.linkedin.com/in/adrian-ciprian-iancu-a2a477391)** · [GitHub](https://github.com/ArtyomITA) · [Hugging Face](https://huggingface.co/adriandj3) · [LinkedIn](https://www.linkedin.com/in/adrian-ciprian-iancu-a2a477391) · [YouTube](https://www.youtube.com/@artyomadriandj3) · [Instagram](https://www.instagram.com/artyomita) · [TikTok](https://www.tiktok.com/@artyomita) · [Site](https://artyomita.github.io/)

[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue)](LICENSE)
[![Model on Hugging Face](https://img.shields.io/badge/model-Liquid%20Fusion%20VL%202B-yellow?logo=huggingface&logoColor=white)](https://huggingface.co/adriandj3/Liquid-Fusion-VL-2B)
[![Runs on PC, CPU and smartphone](https://img.shields.io/badge/runs%20on-PC%20%C2%B7%20CPU%20%C2%B7%20smartphone-76B900)](#how-to-run-it)
[![Open source](https://img.shields.io/badge/open%20source-local--first-brightgreen?logo=opensourceinitiative&logoColor=white)](#credits)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](#how-to-run-it)
[![Language: English and Italian](https://img.shields.io/badge/language-English%20%C2%B7%20Italiano-lightgrey)](README.it.md)

**English** · [Italiano](README.it.md)

<img src="docs/img/vergilius-map.png" alt="Vergilius: the chat on the left answers what is happening in Catania, the ShadowBroker map on the right is centered on the city" width="100%">

<sub>One question, one map. I asked what is happening in Catania: the model called a tool, answered from the result, and the map moved there. Liquid Fusion VL 2B drives both the chat and the map, with layers for flights, ships, earthquakes, alerts, cameras and radio receivers.</sub>

</div>

---

## What it is

Vergilius puts together three things that usually live apart: a language model that runs on your own graphics card, a collection of open sources to understand what is happening in the world, and an interface that ties them together. No API key to an AI provider, no conversation leaving your computer, no subscription.

It is built for **modest machines**. One model does everything: [Liquid Fusion VL 2B](https://huggingface.co/adriandj3/Liquid-Fusion-VL-2B), my model: pound for pound the most complete small model you can run today, the only 2B vision model on the podium in all 10 benchmarks I compared, 5 of them first (tool calling, clicking on real screens, strict instructions). It runs on PC, CPU and smartphone. It writes, calls the tools, looks at the screen and at images, and clicks where it needs to.

## Who it is for

For ordinary people in an emergency, a blackout, a quake or a war, who do not write precise questions. You type it the way you would say it, with typos and slang, "what's going on here?", "is it safe to go to Kherson tomorrow?", "who is on the CB near Milan?", and you get an answer built from live sources, with the date and the source next to every fact.

## In an emergency

What it does for someone who just wants to know what is going on, right now, without learning anything first:

| The situation | What you type | What you get back |
|---|---|---|
| The ground shook | *"What is happening in Catania?"* | The quakes INGV just recorded, how far each one is, at what time, the military bases around, as a numbered list. Say "1" and the map opens it. |
| Something big happened somewhere | *"What's going on in the world?"* | The global threat level, the sentiment, the peak of military flights, with the date and the source. |
| A boat in trouble | *"Which frequencies do the rescuers at sea use?"* | The distress frequencies from the plan (VHF channel 16 and 70, 2182 kHz, digital calling), each marked public or private, and how many more entries exist and how to get them. |
| A storm or a flood is coming | *"Is there a Protezione Civile alert in Naples?"* | The official zone and its colour for hydrogeological, hydraulic and thunderstorm risk, today and tomorrow, with the bulletin's date and its source. |
| The internet is shaky and you want to hear what is out there | *"Let me hear the truckers near Milan"* | The CB frequency and the nearest free receivers, closest first, with how many slots each has free. |
| You are not sure it was really three hours ago | *"How was the situation three hours ago?"* | The map recordings it has, and when it does not have one near that time it says so instead of guessing. |

Every fact comes with its source and its date. When a number is not in the data, the answer says that it is not there.

## See it work

<table>
<tr>
<td width="50%"><img src="docs/img/vergilius-chat.png" alt="A question in the chat, the tool the model called, and its answer"><br><sub><b>Ask in plain words.</b> The chat shows the tool the model called and the answer it built from the result.</sub></td>
<td width="50%"><img src="docs/img/vergilius-radio.png" alt="A public radio receiver near Milan on the map, with its card: place, antenna, bands and the TUNE IN button"><br><sub><b>Radio.</b> Ask for the receivers near a city and the antennas appear on the map. Pick one and its card gives place, antenna and bands, with TUNE IN.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/vergilius-here.png" alt="What is happening here: a table of weather alerts and military bases near Catania, with the map on Catania" width="100%"><br><sub><b>"What is happening here?"</b> It reads where your map is and answers with what it found nearby, each row with its source and time, and says what it checked and found nothing.</sub></td>
</tr>
</table>

<img src="docs/img/vergilius-radio.gif" alt="Asking for the public KiwiSDR receivers near Milan, the antennas lighting up on the map, one selected, TUNE IN, and the first-use notice for KiwiSDR receivers" width="100%">

<sub><b>The radio, start to finish.</b> One question, five antennas on the map, one chosen, TUNE IN. Before you listen, the map shows its first-use notice for KiwiSDR receivers and you decide. Reception only, nothing is ever transmitted.</sub>

## What it can do

**Understand what is happening.** A live map with layers for aircraft (military, private, tracked), ships, satellites, earthquakes, fires, weather alerts, volcanoes, air quality, GPS jamming, internet outages, military bases, power plants, data centers, public cameras and cyber threats. News by subject and by place, alerts from INGV, MeteoAlarm and the Italian Protezione Civile bulletin (yellow, orange and red zones for today and tomorrow, drawn on the map with their real borders), markets, military contracts, insider moves, an archive of past events. The assistant calls the sources by itself when the question needs them.

**"What's happening here?"** One question that reads what your map is showing right now and answers with a numbered list: what is around, how far, from which source, at what time, and what is missing. Say "2" and it opens the second one.

**Listen to the radio.** The map shows KiwiSDR receivers near you. Ask "which frequency do I hear aviation weather on?" and the plan of bands comes back with every network marked as public or private. Ask "let me hear the truckers near Milan" and you get the CB frequency and the nearest free receivers, closest first. Listening only: Vergilius never transmits. Private service networks can be listened to at your own responsibility, and the data always says which kind a network is.

**Work on your computer.** Files, terminal, browser, documents, notes, calendar, scheduled tasks. With the vision model it reads the screen, finds the button and clicks it.

**Remember.** Memories, indexed documents, procedures it learns and reuses.

**Say when it does not know.** This part cost more work than all the others: a small model that lacks the data tends to invent it with confidence. Vergilius checks that the numbers and names in the answer really appear in the tool results, and if they do not, it reruns the answer and asks the model to say so openly. Measured: unsupported figures went from 3 turns out of 35 to 1 out of 36.

## Real answers

These are questions asked of the running system and the answers it gave, translated from Italian, shortened with [...] where marked. Nothing is rewritten: names, numbers and dates are the ones it returned. Every answer here was judged right when I checked it against the sources.

**Ask:** *"What's going on in the world?"*
**Tool:** `osint_situazione`

> **What's going on in the world, summary of 8 December 2026**
>
> **Global threat level:** 39 (status "GUARDED"). Strongly negative sentiment (52/100), peak oracle score 7.2/10 and a peak of military flights recorded: 135 aircraft reported.
>
> [...]

---

**Ask:** *"What is happening in Catania?"*
**Tool:** `osint_intorno` (place: Catania)

> **What is happening in Catania**
>
> | # | What | Source | When | Distance |
> |---|------|--------|------|----------|
> | 1 | Earthquake M2: Costa Catanese (Catania) | INGV | 2026-12-08 22:53 | 15 km |
> | 2 | Earthquake M2: 7 km N of Melilli (SR) | INGV | 2026-12-08 22:51 | 29 km |
> | 3 | Military bases: 2 within 50 km, the closest "Catania" at 0.7 km | ShadowBroker | now (real time) | - |
>
> [...] Tell me the number (1, 2 or 3) and I will show you the event on the map.

---

**Ask:** *"On which frequency do I hear aviation weather?"* (asked about Milan)
**Tool:** `osint_radio` (action: frequencies, category: aero_weather)

> For aviation weather the frequencies in the plan are:
>
> - **HF VOLMET Shannon (Western Europe)**: 3413 kHz, 5505 kHz, 8957 kHz and 13264 kHz. Public network; these channels carry METAR/TAF reports for the airports of Western Europe.
>
> The plan also lists other regions (North America: 3485, 6604, 10051, 13270 kHz; RAF Volmet Military 1: 5450, 11253 kHz). [...]

---

**Ask:** *"Let me hear the truckers near Milan"*
**Tools:** `osint_radio` (frequencies, 27000 kHz), then `osint_radio` (receivers, near Milan, 27000 kHz)

> Here are the receivers for the CB frequency, 27 MHz (27000 kHz), in the Milan area:
>
> 1. **Milano Sdr**: 1.8 km away, 5 free slots (3 of 8 in use), antenna Ala1530, Milan, Italy
> 2. **IZ2442SWL 0.0-30.0 MHz SDR**: 34.3 km, 1 free slot (1 of 2 in use), Wellbrook ALA1530LNP, Capiago Intimiano, Como, Italy
> 3. **0-30 MHz SDR KiwiSDR, IW2KPL Franco**: 44.4 km, 7 free slots (1 of 8 in use), Windom 7-band OFC dipole (42 m, 80 m to 10 m), Bergamo, Italy
> 4. **0-30 MHz SDR, i1fqh, Casale Monferrato**: 67.4 km, 3 free slots (1 of 4 in use), Beverage 150 m north-south, Conzano, Italy
> 5. **0-30 MHz SDR, IK2BIY**: 84.2 km, 2 free slots (0 of 2 in use), G5RV, Botticino, Brescia, Italy
>
> In total **44** receivers were found within 300 km; the first five are listed above and **39** more are not shown. [...]

---

**Ask:** *"Which frequencies do the rescuers at sea use?"*
**Tools:** `osint_radio` (networks, sea), `osint_radio` (frequencies, sea)

> **Frequencies used by rescuers at sea (distress / emergency services)**
>
> | Code | Name | Category | Frequencies (kHz) | Network |
> |------|------|----------|-------------------|---------|
> | `distress_hf_marine` | Marine VHF distress: channel 16 and channel 70 | distress | **156 800**, **156 525** | private |
> | `distress_hf_voice` | International distress and safety, HF/MF voice (GMDSS) | distress | 2182, 4125, 6215, 8291, 12290, 16420 | private |
> | `distress_hf_dsc` | International distress and safety, HF/MF digital selective calling | distress | 2187.5, 4207.5, 6312, 8414.5, 12577, 16804.5 | private |
> | `distress_hf_nbdp` | International distress and safety, HF/MF narrow-band direct printing | distress | 2174.5, 4177.5, 6268, 8376.5, 12520, 16695 | private |
> | `distress_mf_500` | 500 kHz Morse distress (obsolete) | distress | 500 | private |
>
> The total number of entries for the sea zone is **142**; the list shows only the first 30 entries. If you need other frequencies or details on a specific category, ask to repeat with `da=30` (or with a narrower filter). [...] For frequencies above 30 MHz (if there were any) you would need a VHF/UHF receiver, not a KiwiSDR (which only covers up to 30 MHz).

---

**Ask:** *"Is Gazprombank on the American blacklist?"*
**Tool:** `osint_recon` (type: sanctions, value: Gazprombank)

> **Gazprombank** appears on several US sanctions registers (OpenSanctions). Names containing "Gazprombank":
>
> | Listed name | Country | Programs / list |
> |---|---|---|
> | GAZPROMBANK LEASING ZAO | Russia | US-SSI (US OFAC Consolidated, non-SDN), CSL |
> | GAZPROMBANK LATIN AMERICA VENTURES BV | Netherlands | US-SSI, US OFAC Consolidated (non-SDN), CSL |
> | Gazprombank Joint Stock Company | China, India, Kazakhstan, MN, Russia | US-SSI, US-UKRRUS-REL; **US OFAC Specially Designated Nationals (SDN) List**, US OFAC Consolidated (non-SDN), CSL |
>
> [...] Being on one of these lists is not definitive proof of identity or sanctioned status: a further check is needed to confirm.

---

**Ask:** *"Who owns the ship 'Ever Gifen'?"* (with the typo)
**Tools:** `osint_cerca`, `osint_web`, `osint_web`

> The ship "Ever Given" (IMO 9811000) is owned by the Japanese company **Shoei Kisen Kaisha** (operated by Evergreen Marine [...]). The information comes from the web results: the Wikipedia article gives "Owner: Shoei Kisen Kaisha" and other articles mention the same owner.

---

**Ask:** *"Who is behind the domain example dot com?"*
**Tools:** `osint_recon` (type: dns), `osint_recon` (type: whois)

> The domain **example.com** is registered to **IANA** (Registrar: RESERVED-Internet Assigned Numbers Authority). The registration date is **14 August 1995**, with expiry on **13 August 2027**.
>
> The DNS records show that the servers are run by **Cloudflare**:
> - Name servers: `elliott.ns.cloudflare.com` and `hera.ns.cloudflare.com`.
>
> The "entities" list does not name a specific owner or person, only the registration body IANA. So, apart from the registration and the Cloudflare servers, no organization or individual directly tied to the domain can be identified.

---

**Ask:** *"How was the situation three hours ago?"*
**Tool:** `osint_storico` (action: list)

> I did not find a recording of the map that matches three hours ago (2026-12-08 17:48 UTC). The most recent snapshots saved are:
>
> - **snap-20261208-023241-3**: 2026-12-08 02:32 UTC
> - **snap-20261208-023216-2**: 2026-12-08 02:32 UTC
> - **snap-20261208-023145-1**: 2026-12-08 02:31 UTC
> - **snap-20260820-004659-0**: 2026-08-20 00:46 UTC
>
> None of these is close to 17:48 UTC. [...]

---

**Ask:** *"Add these two points to the map: 50.45 30.52 and 46.48 30.72"*
**Tool:** `osint_segni`

> The two points have been marked on the map:
>
> - **50.45° N, 30.52° E**
> - **46.48° N, 30.72° E**
>
> The map now shows these markers. [...]

## The numbers

| What I measured | Result |
|---|---|
| Question bench (English and Italian), current harness | **221 of 226 checks passed, 98%**, up 6.2 points against the previous harness on paired questions |
| 55 questions written the way ordinary people write (typos, slang, vague wording), judged one by one, before and after the harness work | answers fully right **from 29% to 42%**, answers wrong **from 22% to 9%** |
| Numbers in an answer that no tool result supports | from 3 turns in 35 to 1 in 36 |
| CUDA graphs on Pascal cards (llama.cpp [PR #27721](https://github.com/ggml-org/llama.cpp/pull/27721)) | **+40%** speed on this architecture, output identical character for character |

## How it works

```
    AVVIA-VERGILIUS.bat
            │
     boot/  ├── profile page (port 7001)
            │
            ├── llama-swap ──── llama.cpp ──── the model on the GPU
            │                                  (Liquid Fusion VL 2B: text, tools and vision)
            ├── ChromaDB ────── memories and indexed documents
            │
            ├── odysseus/ ───── the assistant: chat, tools, agent (port 7000)
            │
            └── shadowbroker/ ─ the sources: collection, analysis, map (port 3000)
```

Two independent projects, both under AGPL-3.0, that Vergilius integrates and starts together:

- **[Odysseus](https://github.com/odysseus-dev/odysseus)**: the assistant
- **[ShadowBroker](https://github.com/bigbodycobain/shadowbroker)**: the intelligence

The glue is the harness (`odysseus/src/harness_v7.py`, current variant H13f): it decides which tools the 2B model sees for each question, writes the recipe for each tool, and checks the answer against the tool results before it goes out. The rule I hold myself to: the model never gets a worse answer to save space. A cap, a short list or a compact form must say what was left out and how to get it (the next N, the numbers, the next page), and it stays only if the answers on the real questions are equal or better.

## How to run it

You need Windows with Python 3.12, Node.js, and an NVIDIA GPU with at least 8 GB (it also runs on CPU alone, more slowly).

```
git clone --recursive https://github.com/ArtyomITA/vergilius.git
cd vergilius
python scripts/scarica-modelli.py      # ~4.2 GB, once
copy llama-swap\config.example.yaml llama-swap\config.yaml
AVVIA-VERGILIUS.bat                    # double click
```

`--recursive` is needed because Odysseus and ShadowBroker are separate projects, linked as submodules (if you forgot it: `git submodule update --init`). In `llama-swap\config.yaml`, replace `<VERGILIUS>` with the folder where you cloned the project, and put in `llama\` the llama.cpp release for your card (for older NVIDIA GPUs: CUDA 12.4).

A page opens with four profiles. Pick the one you need:

| profile | what it starts |
|---|---|
| **ShadowBroker** | only the source collection and analysis |
| **Vergilius Chat** | only the assistant, without the sources |
| **Lite** | assistant + sources, without voice and avatar |
| **Full** | everything, voice and avatar included |

On the first visit the user is `admin` with the password `admin`: the login screen reminds you, and you can change it in the settings.

### Settings

Two files, kept apart on purpose:

- **`vergilius.env`**: choices that hold on any machine: how long the model may reason before calling a tool, how the conversation cache is reused, the rules against invented answers. Every line has the measurement that justifies it in a comment.
- **`vergilius-hardware.env`**: choices tuned for one specific GPU (the repository ships the profile of a GTX 1080). If you have another card, delete it: the program works anyway, and you tune those lines whenever you like.

For those who want to go deep: `scripts/vergilius-binario-pascal.ps1` turns on CUDA graphs on Pascal cards, which llama.cpp keeps off because of a regression measured in 2024 on a different kind of model. On our architecture they are worth 40% more speed, with identical output ([PR ggml-org/llama.cpp#27721](https://github.com/ggml-org/llama.cpp/pull/27721)).

## Research born from Vergilius

To run an assistant well on a GTX 1080 I had to measure and write down a lot of things. The ones useful to others I published separately, in English:

- [minicpm5-kernel-pascal](https://github.com/ArtyomITA/minicpm5-kernel-pascal): MiniCPM5-2B from 33 to 83 tokens per second on Pascal, with identical-output kernels, plus notes on what really helps on these cards, on one-token decisions and on full training in 8 GB.
- [bonsai2-ternary-pascal](https://github.com/ArtyomITA/bonsai2-ternary-pascal): Ternary Bonsai 2 9B 51% faster on the same card, with identical logits, and the kit to train a LoRA on top of it.
- [TernaryPilot v1](https://huggingface.co/adriandj3/TernaryPilot-v1-Computer-Browser-Use-LoRA): a LoRA for computer and browser use with Ternary Bonsai, trained on the 1080.

## Credits

Vergilius stands on other people's work, and I am grateful for it:

- **[Odysseus](https://github.com/odysseus-dev/odysseus)** (AGPL-3.0): the assistant, chat and agent loop.
- **[ShadowBroker](https://github.com/bigbodycobain/shadowbroker)** (AGPL-3.0): source collection, analysis and the map.
- **[llama.cpp](https://github.com/ggml-org/llama.cpp)** (MIT) and **[llama-swap](https://github.com/mostlygeek/llama-swap)** (MIT): the engine that runs the model and the switch that serves it.
- **[Liquid AI](https://www.liquid.ai)**: LFM3-1.7B and LFM3-VL-2B, the models Liquid Fusion VL 2B is merged from (LFM Open License v1.0).
- **[ChromaDB](https://github.com/chroma-core/chroma)** (Apache-2.0): memories and indexed documents.
- The open data behind the map: INGV, MeteoAlarm, the Protezione Civile bulletin (CC BY 4.0, Dipartimento della Protezione Civile), GDELT, OpenSky, USGS, NASA FIRMS, KiwiSDR, OpenStreetMap contributors, and the others listed with their licenses in `shadowbroker/DATA-ATTRIBUTION.md`.

The full list of components and licenses is in [`NOTICE.md`](NOTICE.md).

## Cite

If Vergilius helps your work, please cite it:

```bibtex
@software{iancu2026vergilius,
  author = {Iancu, Adrian Ciprian},
  title  = {Vergilius: an OSINT emergency harness on Liquid Fusion VL 2B},
  year   = {2026},
  url    = {https://github.com/ArtyomITA/vergilius}
}
```

## License

AGPL-3.0, like the two projects it integrates. In practice: you can use it, study it, modify it and redistribute it; if you offer it to others as a network service, you must publish your changes.

---

<div align="center">

Made by **Adrian Ciprian Iancu** · [GitHub](https://github.com/ArtyomITA) · [Hugging Face](https://huggingface.co/adriandj3) · [LinkedIn](https://www.linkedin.com/in/adrian-ciprian-iancu-a2a477391) · [YouTube](https://www.youtube.com/@artyomadriandj3) · [Instagram](https://www.instagram.com/artyomita) · [TikTok](https://www.tiktok.com/@artyomita) · [Site](https://artyomita.github.io/)

[Italiano](README.it.md)

</div>
