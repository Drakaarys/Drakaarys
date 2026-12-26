<div align="center">
<img src="assets/hero.svg" width="100%" alt="Anant Sharma — I build full-stack products and fix the bugs that only show up in production.">
<p>
<a href="https://drakaarys.github.io/"><picture><source media="(prefers-color-scheme: light)" srcset="assets/light/link-portfolio.svg"><img src="assets/dark/link-portfolio.svg" alt="Portfolio" height="34"></picture></a>&nbsp;
<a href="https://github.com/Drakaarys"><picture><source media="(prefers-color-scheme: light)" srcset="assets/light/link-github.svg"><img src="assets/dark/link-github.svg" alt="GitHub" height="34"></picture></a>&nbsp;
<a href="https://www.linkedin.com/in/anant-sharma-70a961322/"><picture><source media="(prefers-color-scheme: light)" srcset="assets/light/link-linkedin.svg"><img src="assets/dark/link-linkedin.svg" alt="LinkedIn" height="34"></picture></a>&nbsp;
<a href="https://leetcode.com/u/Drakaryz/"><picture><source media="(prefers-color-scheme: light)" srcset="assets/light/link-leetcode.svg"><img src="assets/dark/link-leetcode.svg" alt="LeetCode" height="34"></picture></a>&nbsp;
<a href="https://codeforces.com/profile/Drakaryz"><picture><source media="(prefers-color-scheme: light)" srcset="assets/light/link-codeforces.svg"><img src="assets/dark/link-codeforces.svg" alt="Codeforces" height="34"></picture></a>&nbsp;
<a href="mailto:sharmanant06@gmail.com"><picture><source media="(prefers-color-scheme: light)" srcset="assets/light/link-email.svg"><img src="assets/dark/link-email.svg" alt="Email" height="34"></picture></a>
</p>
</div>

<br>

<picture><source media="(prefers-color-scheme: light)" srcset="assets/light/sec-1.svg"><img src="assets/dark/sec-1.svg" alt="I — Field notes" width="100%"></picture>

Computer Science and Engineering undergrad at **ABV-IIITM Gwalior**, class of 2028.
AI training contractor at **Mercor**, software engineering intern at **villow AI**,
LeetCode **Knight** and Codeforces **Specialist**.

> **★ Landed in Google's Agent Development Kit:** on Windows, saving an artifact whose name had a `:` or `|`,
> a trailing dot or a device name like `con.txt` crashed deep in `mkdir` and came back as a 500.
> ADK now rejects it up front with an error that names the problem.
> [google/adk-python#8696](https://github.com/google/adk-python/pull/8696) · [#8732](https://github.com/google/adk-python/pull/8732)

**96 pull requests merged:** 76 into [llm4s](https://github.com/llm4s/llm4s/pulls?q=is%3Apr+author%3ADrakaarys+is%3Amerged),
18 into [Kubescape](https://github.com/kubescape/kubescape/pulls?q=is%3Apr+author%3ADrakaarys+is%3Amerged)
and 2 into [Google ADK](https://github.com/google/adk-python/pulls?q=is%3Apr+author%3ADrakaarys+is%3Amerged).
I also reported and diagnosed 3 bugs in the [Vercel AI SDK](https://github.com/vercel/ai) (auth in the Claude Code and Codex harnesses);
the fixes shipped in [#26390](https://github.com/vercel/ai/pull/26390), [#26394](https://github.com/vercel/ai/pull/26394)
and [#26402](https://github.com/vercel/ai/pull/26402), crediting my reports.

```diff
# google/adk-python#8696
- On Windows, an artifact named like notes:v2.txt crashed in mkdir and came back as a 500
+ ADK rejects it up front with an error that names the character

# kubescape/kubescape#6796
- Scan reports included a PodTemplate's env values and secrets
+ They are redacted

# kubescape/kubescape#7150
- An empty resourceNames entry in an RBAC rule was matched differently from the Kubernetes authorizer
+ The attack-scenario engine matches it exactly as the authorizer does

# kubescape/kubescape#6819
- A CVE exception didn't apply when grype reported the match under its GHSA ID
+ The exception applies under any of the CVE's IDs

# llm4s/llm4s#4026
- Docker stops responding → stopping a container hangs forever, blocking JVM exit
+ Those commands now time out after 1 minute

# llm4s/llm4s#4022
- The longest possible timeout overflowed: some waits ended at once, others crashed
+ Deadlines are capped and never overflow

# llm4s/llm4s#3953
- AWS secret keys and Azure account keys weren't masked by redaction
+ Now they are

# llm4s/llm4s#3957
- A retrieved document could give the reranker instructions and rig its own score
+ Documents are fenced and treated as data
```

<sub>[adk-python#8696](https://github.com/google/adk-python/pull/8696) · [kubescape#6796](https://github.com/kubescape/kubescape/pull/6796) · [kubescape#7150](https://github.com/kubescape/kubescape/pull/7150) · [kubescape#6819](https://github.com/kubescape/kubescape/pull/6819) · [#4026](https://github.com/llm4s/llm4s/pull/4026) · [#4022](https://github.com/llm4s/llm4s/pull/4022) · [#3953](https://github.com/llm4s/llm4s/pull/3953) · [#3957](https://github.com/llm4s/llm4s/pull/3957) — [more merged PRs](https://github.com/pulls?q=is%3Apr+author%3ADrakaarys+archived%3Afalse+is%3Amerged)</sub>

<br>

<picture><source media="(prefers-color-scheme: light)" srcset="assets/light/sec-2.svg"><img src="assets/dark/sec-2.svg" alt="II — Star chart" width="100%"></picture>

<img src="assets/chart.svg" width="100%" alt="Star chart of my toolkit">

<br>

<picture><source media="(prefers-color-scheme: light)" srcset="assets/light/sec-3.svg"><img src="assets/dark/sec-3.svg" alt="III — Catalogue of objects" width="100%"></picture>

<p align="center">
<a href="https://github.com/Drakaarys/Intervieww-AI"><img src="assets/obj-01.svg" width="49%" alt="InterVue: Mock-interview platform that asks questions based on your resume, using LLM APIs."></a>
<a href="https://github.com/Drakaarys/Nova"><img src="assets/obj-02.svg" width="49%" alt="Nova: Turns “breakfast for 2 under Rs 300” or a fridge photo into a budget-checked cart."></a>
<a href="https://github.com/Drakaarys/paperplane"><img src="assets/obj-03.svg" width="49%" alt="PaperPlanes: Reads papers and tracks claims across them. I built the React frontend and the AWS deployment."></a>
</p>
<p align="center"><sub>try them live → <a href="https://interviewwai.netlify.app">InterVue</a> &nbsp;·&nbsp; <a href="https://d2aqm8yvsfct8d.cloudfront.net">Nova</a></sub></p>

<br>

<picture><source media="(prefers-color-scheme: light)" srcset="assets/light/sec-4.svg"><img src="assets/dark/sec-4.svg" alt="IV — Orbits" width="100%"></picture>


<img src="assets/dark/orbit.svg" height="12" alt="">&nbsp; **AI Training Contractor (freelance)**, Mercor (remote) &nbsp;<sub><code>Oct 2026 – Dec 2026</code></sub>  
Evaluated LLM responses and wrote prompts and reference answers.

<img src="assets/dark/orbit.svg" height="12" alt="">&nbsp; **Software Engineering Intern**, villow AI (remote) &nbsp;<sub><code>Aug 2026 – Present</code></sub>  
Added Redis caching that cut average task routing time from 1.2s to 350ms.

<br>

<picture><source media="(prefers-color-scheme: light)" srcset="assets/light/sec-5.svg"><img src="assets/dark/sec-5.svg" alt="V — The sky this year" width="100%"></picture>

<img src="assets/sky.svg" width="100%" alt="My contributions this year, drawn as a night sky">

<br>

<img src="assets/footer.svg" width="100%" alt="clear skies">

<!-- <p align="center"><sub><i>every image here is hand-rolled SVG · generated by <code>scripts/build.py</code> · the sky redraws itself nightly</i></sub></p> -->
