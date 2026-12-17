# alalAI System Demo Guide

## Purpose and timing

This is a read-aloud presenter script and click-by-click guide for demonstrating alalAI, from user sign-in through the administrator console. The complete walkthrough takes about 12-15 minutes. Use a test account and sample data; do not use a real user's device details or troubleshooting history.

## Before the presentation

- Start the application and open its URL in a browser.
- Prepare two separate accounts: one regular user and one administrator. Use the credentials provided for the demo; do not put passwords in slides or this guide.
- Confirm that the administrator account can open the admin console.
- Check the internet connection if you plan to open the YouTube tutorial.
- Use the sample webcam problem below. It reaches a troubleshooting step that displays a YouTube video link.
- Rehearse the exact webcam prompt once and confirm the test environment classifies it as **Camera & webcam** before the presentation.
- If live AI or screenshot reading is unavailable, explain that availability depends on the system configuration. Guided troubleshooting and typed error lookup can still be demonstrated where available.

## Opening script

> Magandang araw. Ipapakita ko ang alalAI, isang web application na tumutulong sa mga user na mag-troubleshoot ng karaniwang problema sa computer at iba pang device. Sa halip na magbigay agad ng iisang sagot, nagtatanong ito ng follow-up questions at nagbibigay ng sunod-sunod na gabay. Ipapakita ko rin kung paano nai-save ang sessions, paano mabubuksan ang report at learning features, at kung anong mga tool ang available sa administrator. Safety reminder: gabay lamang ang alalAI; hindi nito direktang sinusuri o kinukumpuni ang device, at ang risky na hardware work ay dapat ipaubaya sa technician.

## Part 1: Sign in as a user

1. Open the app and choose **Log in** (`/login`). For a first-time user, choose **Create an account** (`/register`), complete the registration form, then sign in.
2. Enter the regular demo account credentials. Do not use the administrator account for this portion.
3. Point out the main navigation: **New chat**, **My devices**, **Learn**, and **Recent chats**. The header also provides the appearance toggle and account controls.

**Presenter script**

> Nagsisimula ang user sa regular na account. Makikita rito ang pangunahing navigation para sa bagong troubleshooting, saved devices, learning resources, at mga naunang conversation. May hiwalay ding administrator account at hindi ito kapareho ng regular user access.

## Part 2: Start a troubleshooting conversation

1. On the home screen, show the optional device details. Choose a device type such as **Laptop**; brand and model can be supplied if known. Explain that these details help personalize the session but should not be guessed.
2. In the problem box, enter this sample:

   **My Windows laptop webcam is not working in any app.**

3. Select **Send message**. If the browser asks for microphone or file access, decline unless you are intentionally demonstrating that optional feature.
4. The guided conversation should open under **Camera & webcam**. Explain that the app asks one question at a time and offers buttons as well as a reply box for a written answer.
5. At the question about whether the camera fails in one app or everywhere, choose **It fails in all apps**.
6. On **Check camera permissions**, explain the step, then choose **Still not working** to continue the example. This is a demo answer; do not change Windows settings on the presentation computer.
7. Show the next step, **Restart the camera driver**. Point out its tutorial:

   **Update or reinstall a driver in Device Manager** — [Open the YouTube video](https://youtu.be/qzpKGFDmd-Y)

   Explain that tutorial links are provided on relevant steps. Opening the link requires an internet connection and may open a new tab. For the demo, show the link without actually changing or uninstalling a driver.
8. To demonstrate the completed flow without making a real repair, choose **It worked**. Explain that this records a simulated successful outcome for the example.

**Presenter script**

> Para makita ang video link, gagamit ako ng sample na webcam problem. Pipiliin ko ang “It fails in all apps,” at sasabihin kong hindi pa naayos ang camera-permission check. Ipapakita ng system ang susunod na safe guided step at ang kaugnay na YouTube tutorial. Demo simulation lamang ito; hindi ako magbabago ng driver o setting sa computer.

## Part 3: Show the result, report, and learning tools

1. On the result screen, point out the status, possible cause, and **What you learned** section. Emphasize that the displayed cause is a likely explanation, not a confirmed diagnosis.
2. Open **View report**. Show the problem statement, answers and steps, outcome, and reference links.
3. Demonstrate **Download PDF**, **Print**, or **Copy as text** if appropriate for the presentation. Do not save or share a report containing personal data.
4. Return to the result and choose **Teach me what happened**. Show the available **Simple**, **Beginner**, and **Professional** explanation levels. Mention that the lesson is an educational aid, not a device diagnosis.
5. Point out the optional star rating and comment form. A demo presenter can leave it untouched or submit only clearly identified test feedback.

## Part 4: Tour the other user features

Use the main menu or the relevant links to briefly show these areas:

- **My devices:** add, edit, set a default, or remove a saved device. Use only a demo device and avoid deleting real user records.
- **History / Recent chats:** review saved sessions. Active or unfinished sessions can be continued; completed sessions can be opened to review their conversation and report.
- **Learn:** open the learning hub, start a troubleshooting lesson, or use **Check an error**.
- **Check an error:** type a sample message such as `DNS_PROBE_FINISHED_NO_INTERNET`, or use a prepared non-sensitive screenshot if screenshot analysis is enabled. Remind the audience to cover passwords and other private information before uploading an image.
- **Profile and Settings:** show account details, saved-device links, password management, privacy choices, and the Dark mode / Light mode preference.
- **Help and Privacy Notice:** show where users can read help information and the explanation of how account and troubleshooting data are handled.
- **Voice input and image attachment:** point out the microphone and image controls on the home composer. They are optional; voice support depends on the browser, and screenshot reading depends on AI configuration.

**Presenter script**

> Bukod sa guided chat, may history para balikan ang sessions, device list para hindi paulit-ulit maglagay ng impormasyon, at Learn section para mas maunawaan ang mga hakbang. May error helper din para sa error text o screenshot. Bago mag-upload ng screenshot, kailangang takpan ang passwords at iba pang sensitibong detalye.

## Part 5: Open the administrator console

1. Sign out of the regular account if needed, then open the separate administrator sign-in page (`/admin/login`) and use the authorized admin demo account.
2. Open **Overview**. Point out the summary cards, session outcomes, problem areas, and AI-use counts.
3. Briefly tour the following sections:
   - **Users:** search and review accounts. Do not change roles during a live demo.
   - **Sessions:** filter by outcome or problem area and review session records. Explain that closing or deleting a session changes data; do not do either on production records.
   - **Knowledge base:** review the areas and decision-tree outline.
   - **Error cases:** review the messages recognized by the error helper.
   - **Edit files:** open a sample file editor and show the validation notice. Choose **Cancel**; do not save changes to live knowledge data during the presentation.
   - **AI settings:** show availability and model/provider information. The API key is not displayed. Avoid pausing AI or retrying a provider unless this is an approved test environment.
   - **Audit log:** show where administrative changes are recorded.

**Presenter script**

> Sa administrator console, maaaring i-monitor ang system, mag-review ng users at sessions, at mamahala ng knowledge content at AI settings. May validation para sa knowledge files at may audit log para sa mga admin action. Para maprotektahan ang live data, review lamang ang gagawin natin ngayon—hindi tayo magde-delete ng session, magpapalit ng role, o magsa-save ng bagong configuration.

## Closing script

> Ipinakita ng demo ang buong pangunahing flow: pag-sign in, pagpasok ng device problem, pagsunod sa guided questions, pagbukas ng kaugnay na tutorial, pag-review ng result at report, at paggamit ng history at learning tools. Ipinakita rin ang administrator console para sa monitoring at maingat na content management. Nakakatulong ang alalAI sa mga karaniwang troubleshooting task, pero hindi nito mapapalitan ang hands-on inspection ng kwalipikadong technician.

## Quick presenter checklist

- [ ] Regular user and administrator accounts are ready.
- [ ] The user flow is completed before presenting, or the sample account is reset.
- [ ] The webcam sample reaches **Restart the camera driver** and its YouTube link.
- [ ] The YouTube link can open, or the presenter is ready to show the link without opening it.
- [ ] No personal screenshots, passwords, or real user records are visible.
- [ ] Administrator actions are limited to viewing; no live data is changed or deleted.
