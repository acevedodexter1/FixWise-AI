"""Small, local translation catalog for the user-facing interface."""
from flask import session

LANGUAGE_LABELS = {
    "en": "English",
    "tl": "Filipino (Tagalog)",
    "ceb": "Bisaya (Cebuano)",
}

TRANSLATIONS = {
    "Sources cited for this summary": {
        "tl": "Mga sangguniang binanggit para sa buod na ito",
        "ceb": "Mga tinubdan nga gigamit sa maong katingbanan",
    },
    "Sources cited for this lesson": {
        "tl": "Mga sangguniang binanggit para sa araling ito",
        "ceb": "Mga tinubdan nga gigamit sa maong leksyon",
    },
    "Checked": {"tl": "Sinuri noong", "ceb": "Gisusi niadtong"},
    "Step 1 of 2": {"tl": "Hakbang 1 sa 2", "ceb": "Lakang 1 sa 2"},
    "Step 2 of 2": {"tl": "Hakbang 2 sa 2", "ceb": "Lakang 2 sa 2"},
    "Choose your language": {"tl": "Piliin ang iyong wika", "ceb": "Pilia ang imong pinulongan"},
    "Select the language you prefer for the interface and AI-written summaries.": {
        "tl": "Piliin ang wikang gusto mong gamitin sa mga pahina at sa mga buod na likha ng AI.",
        "ceb": "Pilia ang pinulongan nga gusto nimong makita sa mga panid ug sa mga katingbanan nga gihimo sa AI.",
    },
    "Finish setup": {"tl": "Tapusin ang pagsasaayos", "ceb": "Kompletoha ang pag-andam"},
    "Back": {"tl": "Bumalik", "ceb": "Balik"},
    "Back to home": {"tl": "Bumalik sa pangunahing pahina", "ceb": "Balik sa pangunang panid"},
    "Check error": {"tl": "Suriin ang mensahe ng problema", "ceb": "Susiha ang mensahe sa problema"},
    "No account is needed. Your choices are kept for this browsing session.": {
        "tl": "Hindi mo kailangang magparehistro. Nananatili ang mga pinili mo habang ginagamit mo ang serbisyong ito.",
        "ceb": "Dili kinahanglan magparehistro. Magpabilin ang imong mga gipili samtang gigamit nimo kini nga serbisyo.",
    },
    "Choose an experience level to continue.": {
        "tl": "Pumili ng antas ng kaalaman para magpatuloy.",
        "ceb": "Pilia ang lebel sa kahibalo aron mopadayon.",
    },
    "Choose a language to continue.": {
        "tl": "Pumili ng wika para magpatuloy.",
        "ceb": "Pilia ang pinulongan aron mopadayon.",
    },
    "Display": {"tl": "Iskrin", "ceb": "Iskrin"},
    "Internet and network": {"tl": "Internet at koneksyon", "ceb": "Internet ug koneksyon"},
    "Audio": {"tl": "Tunog", "ceb": "Tingog"},
    "Performance": {"tl": "Bilis ng kompyuter", "ceb": "Kakusog sa kompyuter"},
    "USB devices": {"tl": "Mga kagamitang USB", "ceb": "Mga gamit nga USB"},
    "Keyboard and mouse": {"tl": "Teklado at mouse", "ceb": "Teklado ug mouse"},
    "Bluetooth": {"tl": "Bluetooth", "ceb": "Bluetooth"},
    "Camera & webcam": {"tl": "Kamera at webcam", "ceb": "Kamera ug webcam"},
    "Battery and charging": {"tl": "Baterya at pagkakarga", "ceb": "Baterya ug pagkarga"},
    "Apps & software": {"tl": "Mga aplikasyon at programa", "ceb": "Mga aplikasyon ug programa"},
    "Storage": {"tl": "Imbakan", "ceb": "Tipiganan"},
    "Windows update & install": {"tl": "Pagpapabago at paglalagay ng Windows", "ceb": "Pagbag-o ug pagbutang sa Windows"},
    "Startup and blue screen": {"tl": "Pagbukas at asul na iskrin", "ceb": "Pagsugod ug asul nga iskrin"},
    "Overheating & fan noise": {"tl": "Sobrang init at ingay ng bentilador", "ceb": "Sobra nga kainit ug kasaba sa bentilador"},
    "Scam pop-ups & malware": {"tl": "Mga mapanlinlang na pop-up at malware", "ceb": "Mga malimbong nga pop-up ug malware"},
    "Not sure yet": {"tl": "Hindi pa matukoy", "ceb": "Dili pa sigurado"},
    "Home": {"tl": "Pangunahing pahina", "ceb": "Pangunang panid"},
    "Check an error": {"tl": "Suriin ang mensahe ng problema", "ceb": "Susiha ang mensahe sa problema"},
    "Language & experience": {"tl": "Wika at antas ng kaalaman", "ceb": "Pinulongan ug lebel sa kahibalo"},
    "History": {"tl": "Kasaysayan", "ceb": "Kasaysayan"},
    "My devices": {"tl": "Mga kagamitan ko", "ceb": "Akong mga gamit"},
    "Devices": {"tl": "Mga kagamitan", "ceb": "Mga gamit"},
    "Admin": {"tl": "Tagapangasiwa", "ceb": "Tigdumala"},
    "Log in": {"tl": "Pumasok", "ceb": "Pagsulod"},
    "Log out": {"tl": "Lumabas", "ceb": "Paggawas"},
    "Create account": {"tl": "Magparehistro", "ceb": "Magparehistro"},
    "Sign up": {"tl": "Magparehistro", "ceb": "Magparehistro"},
    "Safety first": {"tl": "Kaligtasan muna", "ceb": "Kaluwasan una"},
    "Safety first.": {"tl": "Kaligtasan muna.", "ceb": "Kaluwasan una."},
    "Guided troubleshooting for Windows 10 and 11. Describe the problem, follow safe steps, and learn why they work.": {
        "tl": "May gabay sa pag-aayos ng problema sa Windows 10 at 11. Ilarawan ang problema, sundin ang ligtas na mga hakbang, at alamin kung bakit mabisa ang mga ito.",
        "ceb": "Giya sa pagsulbad sa mga problema sa Windows 10 ug 11. Ihulagway ang problema, sunda ang luwas nga mga lakang, ug sabta kon nganong epektibo kini.",
    },
    "alalAI gives safe, user-level steps only. It does not replace a technician or give board-level or electrical repair instructions.": {
        "tl": "Mga ligtas na hakbang para sa karaniwang gumagamit lamang ang ibinibigay ng alalAI. Hindi ito kapalit ng tekniko at hindi ito nagbibigay ng tagubilin sa pagkukumpuni ng circuit board o mga bahaging elektrikal.",
        "ceb": "Luwas nga mga lakang alang sa kasagarang tiggamit lamang ang ihatag sa alalAI. Dili kini mopuli sa teknisyan ug dili usab kini mohatag og mga panudlo sa pag-ayo sa circuit board o sa mga kable.",
    },
    "Made for students and everyday computer users": {
        "tl": "Para sa mga estudyante at pangkaraniwang gumagamit ng kompyuter",
        "ceb": "Alang sa mga estudyante ug kasagarang tiggamit og kompyuter",
    },
    "Personalize your help": {"tl": "Iangkop ang tulong", "ceb": "Iangay ang tabang"},
    "Welcome to alalAI": {"tl": "Maligayang pagdating sa alalAI", "ceb": "Maayong pag-abot sa alalAI"},
    "Choose your guidance level": {"tl": "Piliin ang antas ng gabay", "ceb": "Pilia ang lebel sa giya"},
    "Get safe, clear help for Windows 10 and 11. Choose how much technical detail you prefer. You can change this any time.": {
        "tl": "Kumuha ng malinaw at ligtas na tulong para sa Windows 10 at 11. Piliin kung gaano karaming teknikal na detalye ang gusto mo. Maaari mo itong baguhin anumang oras.",
        "ceb": "Pangayo og klaro ug luwas nga tabang para sa Windows 10 ug 11. Pilia kon unsa kadaghan nga teknikal nga detalye ang gusto nimo. Mahimo nimo kining usbon bisan kanus-a.",
    },
    "Choose your technical experience level": {"tl": "Piliin ang antas ng kaalaman sa teknolohiya", "ceb": "Pilia ang lebel sa kahibalo sa teknolohiya"},
    "Keep it simple": {"tl": "Gawing payak", "ceb": "Pasayon-a"},
    "Non-technical": {"tl": "Hindi teknikal", "ceb": "Dili teknikal"},
    "Everyday language, clear steps, and no assumed computer knowledge.": {
        "tl": "Pang-araw-araw na pananalita at malinaw na mga hakbang, nang hindi ipinapalagay na may alam ka na sa kompyuter.",
        "ceb": "Kasagarang pinulongan ug klaro nga mga lakang; dili magdahom nga nahibalo ka na mogamit og kompyuter.",
    },
    "Guide me through": {"tl": "Gabay sa bawat hakbang", "ceb": "Giyahi ko sa matag lakang"},
    "Beginner / some knowledge": {"tl": "Baguhan / may kaunting alam", "ceb": "Bag-o pa / adunay gamayng kahibalo"},
    "Plain explanations with helpful context as you go.": {
        "tl": "Mga paliwanag na madaling sundan at may dagdag na konteksto.",
        "ceb": "Sayong sabton nga mga pagpasabot ug dugang nga konteksto samtang nagpadayon.",
    },
    "Show the details": {"tl": "Ipakita ang mga detalye", "ceb": "Ipakita ang mga detalye"},
    "Professional technician": {"tl": "Propesyonal na tekniko", "ceb": "Propesyonal nga teknisyan"},
    "More technical context, terminology, and expanded explanations.": {
        "tl": "Mas maraming teknikal na konteksto, termino, at mas detalyadong paliwanag.",
        "ceb": "Dugang teknikal nga konteksto, mga termino, ug mas lawom nga pagpasabot.",
    },
    "Preferred language": {"tl": "Piniling wika", "ceb": "Piniling pinulongan"},
    "English": {"tl": "English", "ceb": "English"},
    "Filipino (Tagalog)": {"tl": "Filipino (Tagalog)", "ceb": "Filipino (Tagalog)"},
    "Bisaya (Cebuano)": {"tl": "Bisaya (Cebuano)", "ceb": "Bisaya (Cebuano)"},
    "Continue": {"tl": "Magpatuloy", "ceb": "Padayon"},
    "Save preferences": {"tl": "I-save ang mga pinili", "ceb": "I-save ang mga pinili"},
    "Cancel": {"tl": "Kanselahin", "ceb": "Kanselahon"},
    "Something not working?": {"tl": "May hindi ba gumagana?", "ceb": "Naay dili moandar?"},
    "Choose your device, tell us what is wrong, and get safe steps one at a time.": {
        "tl": "Piliin ang kagamitan, ilarawan ang problema, at sundin ang ligtas na mga hakbang nang paisa-isa.",
        "ceb": "Pilia ang imong kagamitan, isulti ang problema, ug sunda ang luwas nga mga lakang tagsa-tagsa.",
    },
    "guidance": {"tl": "gabay", "ceb": "giya"},
    "Change": {"tl": "Baguhin", "ceb": "Usbon"},
    "What device is it?": {"tl": "Anong kagamitan ito?", "ceb": "Unsa nga kagamitan kini?"},
    "What is going wrong?": {"tl": "Ano ang problema?", "ceb": "Unsa ang problema?"},
    "Desktop PC": {"tl": "Desktop PC", "ceb": "Desktop PC"},
    "Router / Wi-Fi": {"tl": "Router / Wi-Fi", "ceb": "Router / Wi-Fi"},
    "Coming soon": {"tl": "Malapit na", "ceb": "Sa dili madugay"},
    "Wi-Fi / internet": {"tl": "Wi-Fi / internet", "ceb": "Wi-Fi / internet"},
    "Slow or freezing": {"tl": "Mabagal o hindi tumutugon", "ceb": "Hinay o kanunayng mohunong og tubag"},
    "No sound": {"tl": "Walang tunog", "ceb": "Walay tingog"},
    "Black screen": {"tl": "Itim na iskrin", "ceb": "Itom nga iskrin"},
    "Blue screen / will not start": {"tl": "Asul na iskrin / ayaw bumukas", "ceb": "Asul nga iskrin / dili moandar"},
    "Not charging": {"tl": "Hindi nagkakarga", "ceb": "Dili magkarga"},
    "Keyboard / mouse": {"tl": "Keyboard / mouse", "ceb": "Keyboard / mouse"},
    "USB device": {"tl": "USB device", "ceb": "USB device"},
    "Printer": {"tl": "Printer", "ceb": "Printer"},
    "Common problems. Select one to fill in the box.": {
        "tl": "Mga karaniwang problema. Pumili ng isa para ilagay sa kahon.",
        "ceb": "Kasagarang mga problema. Pilia ang usa aron ibutang sa kahon.",
    },
    "My Wi-Fi is connected but websites will not open.": {
        "tl": "Konektado ang Wi-Fi ko pero hindi bumubukas ang mga pahina sa internet.",
        "ceb": "Konektado ang akong Wi-Fi apan dili moabli ang mga panid sa internet.",
    },
    "My computer is very slow and keeps freezing.": {
        "tl": "Napakabagal ng kompyuter ko at madalas itong hindi tumutugon.",
        "ceb": "Hinay kaayo ang akong kompyuter ug kanunay kining mohunong og tubag.",
    },
    "There is no sound from my speakers or headphones.": {
        "tl": "Walang tunog mula sa speaker o headphones ko.",
        "ceb": "Walay tingog gikan sa akong speaker o headphones.",
    },
    "My screen is black or shows nothing.": {
        "tl": "Itim ang iskrin ko o walang ipinapakita.",
        "ceb": "Itom ang akong iskrin o walay gipakita.",
    },
    "My computer shows a blue screen or will not start.": {
        "tl": "Nagpapakita ng asul na iskrin ang kompyuter ko o ayaw nitong bumukas.",
        "ceb": "Nagpakita og asul nga iskrin ang akong kompyuter o dili kini moandar.",
    },
    "My laptop is plugged in but not charging.": {
        "tl": "Nakasaksak ang laptop ko pero hindi nagkakarga ang baterya.",
        "ceb": "Nakasaksak ang akong laptop apan dili magkarga ang baterya.",
    },
    "My keyboard or mouse is not responding.": {
        "tl": "Hindi tumutugon ang keyboard o mouse ko.",
        "ceb": "Dili motubag ang akong keyboard o mouse.",
    },
    "My USB drive is not detected.": {
        "tl": "Hindi nakikilala ang USB drive ko.",
        "ceb": "Dili mailhan ang akong USB drive.",
    },
    "My printer will not print.": {"tl": "Ayaw mag-print ng printer ko.", "ceb": "Dili mo-print ang akong printer."},
    "Or describe it in your own words. English, Tagalog or Bisaya is fine.": {
        "tl": "O ilarawan ito sa sarili mong mga salita. Ayos lang ang English, Tagalog, o Bisaya.",
        "ceb": "O ihulagway kini sa imong kaugalingong mga pulong. Okay ra ang English, Tagalog, o Bisaya.",
    },
    "Which device is this about?": {"tl": "Aling kagamitan ito?", "ceb": "Unsa nga kagamitan kini?"},
    "(optional)": {"tl": "(opsyonal)", "ceb": "(opsyonal)"},
    "No saved device": {"tl": "Walang nakaimbak na kagamitan", "ceb": "Walay natipig nga kagamitan"},
    "Add a device": {"tl": "Magdagdag ng kagamitan", "ceb": "Pagdugang og kagamitan"},
    "so your reports can include its details.": {"tl": "para maisama ang mga detalye nito sa mga ulat mo.", "ceb": "aron maapil ang mga detalye niini sa imong mga ulat."},
    "No account needed. Have an error message?": {"tl": "Hindi mo kailangang magparehistro. May mensahe ba ng error?", "ceb": "Dili kinahanglan magparehistro. Aduna bay mensahe sa sayop?"},
    "alalAI does not guide dangerous electrical work or opening hardware. If something smells burnt or looks swollen, unplug it and see a technician.": {
        "tl": "Hindi nagtuturo ang alalAI ng mapanganib na gawaing elektrikal o pagbukas ng kompyuter. Kung may amoy sunog o may bahaging namamaga, tanggalin ito sa saksakan at magpatingin sa tekniko.",
        "ceb": "Dili motudlo ang alalAI og delikadong buluhaton sa kuryente o pag-abli sa kompyuter. Kon adunay baho og sunog o hubag nga bahin, tangtanga kini sa saksakan ug pakonsulta sa teknisyan.",
    },
    "Check an error screenshot": {"tl": "Suriin ang larawan ng mensahe ng problema", "ceb": "Susiha ang hulagway sa mensahe sa problema"},
    "Guided troubleshooting": {"tl": "May gabay sa pag-aayos ng problema", "ceb": "Giya sa pagsulbad sa problema"},
    "Simple language": {"tl": "Payak na pananalita", "ceb": "Yano nga pinulongan"},
    "Guided explanations": {"tl": "Mga paliwanag na may gabay", "ceb": "Mga pagpasabot nga adunay giya"},
    "Technician detail": {"tl": "Mga detalye para sa tekniko", "ceb": "Mga detalye para sa teknisyan"},
    "one step at a time": {"tl": "paisang hakbang", "ceb": "usa ka lakang matag higayon"},
    "Step": {"tl": "Hakbang", "ceb": "Lakang"},
    "Next question": {"tl": "Susunod na tanong", "ceb": "Sunod nga pangutana"},
    "Why we ask:": {"tl": "Bakit namin itinatanong:", "ceb": "Nganong among gipangutana:"},
    "Try this step": {"tl": "Subukan ang hakbang na ito", "ceb": "Sulayi kini nga lakang"},
    "Low risk": {"tl": "Mababang panganib", "ceb": "Ubos nga risgo"},
    "Take care": {"tl": "Mag-ingat", "ceb": "Pag-amping"},
    "Before you start:": {"tl": "Bago magsimula:", "ceb": "Sa dili pa magsugod:"},
    "What to do": {"tl": "Gagawin", "ceb": "Buhaton"},
    "Command": {"tl": "Utos", "ceb": "Sugo"},
    "Why": {"tl": "Bakit", "ceb": "Ngano"},
    "What to expect": {"tl": "Ano ang aasahan", "ceb": "Unsa ang mapaabot"},
    "Hands-on guide": {"tl": "Gabay na susundan", "ceb": "Praktikal nga giya"},
    "Source": {"tl": "Pinagmulan", "ceb": "Tinubdan"},
    "Choose your answer": {"tl": "Piliin ang sagot", "ceb": "Pilia ang tubag"},
    "Did that fix the problem?": {"tl": "Naayos ba nito ang problema?", "ceb": "Naayo ba niini ang problema?"},
    "It worked": {"tl": "Gumana na", "ceb": "Naglihok na"},
    "Still not working": {"tl": "Hindi pa rin gumagana", "ceb": "Dili gihapon mogana"},
    "I already tried this": {"tl": "Nasubukan ko na ito", "ceb": "Nasulayan ko na kini"},
    "Start over": {"tl": "Magsimula ulit", "ceb": "Sugdi pag-usab"},
    "Resolved": {"tl": "Naayos", "ceb": "Naayo"},
    "Possible cause": {"tl": "Posibleng sanhi", "ceb": "Posibleng hinungdan"},
    "This is a likely explanation, not a confirmed finding.": {
        "tl": "Posibleng paliwanag ito, hindi pa kumpirmadong resulta.",
        "ceb": "Posibleng pagpasabot kini, dili pa kumpirmadong resulta.",
    },
    "What you learned": {"tl": "Mga natutuhan mo", "ceb": "Mga imong nakat-unan"},
    "Professional assistance recommended": {"tl": "Inirerekomenda ang tulong ng propesyonal", "ceb": "Girekomenda ang pagpakonsulta sa propesyonal"},
    "For safety, alalAI does not provide motherboard-level or electrical repair instructions.": {
        "tl": "Para sa kaligtasan, hindi nagbibigay ang alalAI ng tagubilin sa pagkukumpuni ng motherboard o elektrikal na bahagi.",
        "ceb": "Alang sa kaluwasan, dili mohatag ang alalAI og panudlo sa pag-ayo sa motherboard o mga wiring.",
    },
    "Possible causes": {"tl": "Mga posibleng sanhi", "ceb": "Mga posibleng hinungdan"},
    "Bring the report with you.": {"tl": "Dalhin ang ulat mo.", "ceb": "Dad-a ang imong ulat."},
    "It records the problem and the steps already tried, so a technician does not have to start from zero.": {
        "tl": "Nakatala rito ang problema at mga nasubukan mo na para hindi magsimula sa umpisa ang tekniko.",
        "ceb": "Narekord dinhi ang problema ug ang mga lakang nga nasulayan na aron dili na magsugod sa sinugdanan ang teknisyan.",
    },
    "View report": {"tl": "Tingnan ang ulat", "ceb": "Tan-awa ang ulat"},
    "Download PDF": {"tl": "Kunin ang PDF", "ceb": "Kuhaa ang PDF"},
    "Teach me what happened": {"tl": "Ipaliwanag ang nangyari", "ceb": "Pasabta ko sa nahitabo"},
    "Saved to your": {"tl": "Naitala sa iyong", "ceb": "Natipig sa imong"},
    "history": {"tl": "kasaysayan", "ceb": "kasaysayan"},
    "Log in or": {"tl": "Pumasok o", "ceb": "Sulod o"},
    "create an account": {"tl": "magparehistro", "ceb": "magparehistro"},
    "to save this session.": {"tl": "para maitala ang sesyon na ito.", "ceb": "aron matipig kining sesyon."},
    "What alalAI understood": {"tl": "Pag-unawa ng alalAI", "ceb": "Pagsabot sa alalAI"},
    "Device:": {"tl": "Kagamitan:", "ceb": "Gamit:"},
    "sure": {"tl": "kumpiyansa", "ceb": "kasiguroan"},
    "I am not sure enough which area this belongs to, so I will ask instead of guessing.": {
        "tl": "Hindi sapat ang katiyakan ko kung saan ito nabibilang, kaya magtatanong ako sa halip na manghula.",
        "ceb": "Dili pa ko segurado kung asa kini nabahin, busa mangutana ko imbis mangagpas.",
    },
    "What you tried": {"tl": "Mga nasubukan mo", "ceb": "Mga imong nasulayan"},
    "Teach me": {"tl": "Ipaliwanag", "ceb": "Pasabta ko"},
    "Simple": {"tl": "Payak", "ceb": "Yano"},
    "Beginner": {"tl": "Baguhan", "ceb": "Bag-o pa"},
    "Professional": {"tl": "Propesyonal", "ceb": "Propesyonal"},
    "Choose a language and experience level to continue.": {
        "tl": "Pumili ng wika at antas ng kaalaman para magpatuloy.",
        "ceb": "Pilia ang pinulongan ug lebel sa kahibalo aron mopadayon.",
    },
    "Primary navigation": {"tl": "Pangunahing nabigasyon", "ceb": "Pangunang nabigasyon"},
    "Skip to content": {"tl": "Lumaktaw sa nilalaman", "ceb": "Laktawi ang sulod"},
    "Open menu": {"tl": "Buksan ang menu", "ceb": "Ablihi ang menu"},
    "Close menu": {"tl": "Isara ang menu", "ceb": "Sirad-i ang menu"},
    "Get help": {"tl": "Humingi ng tulong", "ceb": "Pagpangayo og tabang"},
    "Your account": {"tl": "Iyong account", "ceb": "Imong account"},
    "Start troubleshooting": {"tl": "Simulan ang pag-aayos ng problema", "ceb": "Sugdi ang pagsulbad sa problema"},
    "Laptop": {"tl": "Laptop", "ceb": "Laptop"},
    "Some detailed troubleshooting instructions are still in English.": {
        "tl": "May ilang detalyadong tagubilin sa pag-aayos ng problema na nasa Ingles pa.",
        "ceb": "Adunay detalyadong mga panudlo sa pagsulbad sa problema nga naa pa sa Iningles.",
    },
    "The interface uses your chosen language. AI summaries and lessons use it when AI is available. Some detailed troubleshooting instructions are still in English.": {
        "tl": "Gagamitin sa mga pahina ang pinili mong wika. Gagamitin din ito sa mga buod at aralin na likha ng AI kapag magagamit ang AI. May ilang detalyadong tagubilin sa pag-aayos ng problema na nasa Ingles pa.",
        "ceb": "Gamiton sa mga panid ang pinulongan nga imong gipili. Gamiton usab kini sa mga katingbanan ug leksyon nga gihimo sa AI kon magamit ang AI. Adunay detalyadong mga panudlo sa pagsulbad sa problema nga naa pa sa Iningles.",
    },
    "Your choices are kept for this browsing session.": {
        "tl": "Mananatili ang mga pinili mo habang ginagamit mo ang serbisyong ito.",
        "ceb": "Magpabilin ang imong mga gipili samtang gigamit nimo kini nga serbisyo.",
    },
    "Choose the language and experience level to continue.": {
        "tl": "Pumili ng wika at antas ng kaalaman para magpatuloy.",
        "ceb": "Pilia ang pinulongan ug lebel sa kahibalo aron mopadayon.",
    },
    "Error helper": {"tl": "Tulong sa mensahe ng problema", "ceb": "Tabang sa mensahe sa problema"},
    "Upload a screenshot or type the message you see.": {
        "tl": "Ipadala ang larawan ng iskrin o isulat ang mensaheng nakikita mo.",
        "ceb": "Ipadala ang hulagway sa iskrin o isulat ang mensaheng imong nakita.",
    },
    "Analysis ready": {"tl": "Handa na ang pagsusuri", "ceb": "Andam na ang pag-usisa"},
    "Here is what I found": {"tl": "Narito ang nakita ko", "ceb": "Mao kini ang akong nakita"},
    "Error on the screen": {"tl": "Mensahe ng problema sa iskrin", "ceb": "Mensahe sa problema sa iskrin"},
    "Possible causes (not confirmed)": {"tl": "Mga posibleng sanhi (hindi pa tiyak)", "ceb": "Mga posibleng hinungdan (wala pa matino)"},
    "Known error": {"tl": "Kilalang mensahe ng problema", "ceb": "Nailhang mensahe sa problema"},
    "I do not recognise this exact message yet. You can still continue with guided troubleshooting.": {
        "tl": "Hindi ko pa nakikilala ang eksaktong mensaheng ito. Maaari ka pa ring magpatuloy sa gabay na pag-aayos ng problema.",
        "ceb": "Wala pa nako mailhi kining eksaktong mensahe. Mahimo gihapon kang mopadayon sa giya sa pagsulbad sa problema.",
    },
    "Closest area": {"tl": "Pinakamalapit na kategorya", "ceb": "Pinakaduol nga matang sa problema"},
    "Check the text, then start": {"tl": "Suriin ang teksto bago magsimula", "ceb": "Susiha ang teksto una magsugod"},
    "You can correct the description before alalAI starts asking questions.": {
        "tl": "Maaari mong itama ang paglalarawan bago magtanong ang alalAI.",
        "ceb": "Mahimo nimong usbon ang paghulagway sa dili pa mangutana ang alalAI.",
    },
    "Problem description": {"tl": "Paglalarawan ng problema", "ceb": "Paghulagway sa problema"},
    "Start guided troubleshooting": {"tl": "Simulan ang gabay na pag-troubleshoot", "ceb": "Sugdi ang giya nga pag-troubleshoot"},
    "Check another error": {"tl": "Suriin ang isa pang mensahe ng problema", "ceb": "Susiha ang laing mensahe sa problema"},
    "Show me the error": {"tl": "Ipakita ang mensahe ng problema", "ceb": "Ipakita ang mensahe sa problema"},
    "Add a screenshot, type the message, or do both.": {
        "tl": "Ipadala ang larawan ng iskrin, isulat ang mensahe, o gawin pareho.",
        "ceb": "Ipadala ang hulagway sa iskrin, isulat ang mensahe, o buhata ang duha.",
    },
    "Add a screenshot": {"tl": "Magdagdag ng larawan ng iskrin", "ceb": "Pagdugang og hulagway sa iskrin"},
    "Drop a screenshot here, or": {"tl": "Ilagay dito ang larawan ng iskrin, o", "ceb": "Ibutang dinhi ang hulagway sa iskrin, o"},
    "browse": {"tl": "pumili ng file", "ceb": "pilia ang payl"},
    "up to 5 MB": {"tl": "hanggang 5 MB", "ceb": "kutob 5 MB"},
    "Tip: press Windows + Shift + S, then Ctrl + V here": {
        "tl": "Paalala: pindutin ang Windows + Shift + S, pagkatapos ay Ctrl + V dito",
        "ceb": "Pahimangno: pindota ang Windows + Shift + S, dayon Ctrl + V dinhi",
    },
    "Preview of the chosen screenshot": {"tl": "Paunang tingin sa piniling larawan", "ceb": "Pasiunang pagtan-aw sa gipiling hulagway"},
    "Remove screenshot": {"tl": "Alisin ang larawan", "ceb": "Tangtanga ang hulagway"},
    "Screenshot reading is off right now. Type the error message instead.": {
        "tl": "Hindi mabasa ngayon ang larawan ng iskrin. Isulat na lang ang mensahe ng problema.",
        "ceb": "Dili mabasa karon ang hulagway sa iskrin. Isulat na lang ang mensahe sa problema.",
    },
    "I could not read that screenshot. The AI model may not accept images, or the picture was unclear. Type the error message below and I will still look it up.": {
        "tl": "Hindi ko mabasa ang larawan ng iskrin. Maaaring hindi tumatanggap ng larawan ang modelo ng AI o malabo ito. Isulat sa ibaba ang mensahe ng problema at hahanapin ko pa rin ito.",
        "ceb": "Wala nako mabasa ang hulagway sa iskrin. Basin dili modawat og mga hulagway ang modelo sa AI o dili klaro ang hulagway. Isulat sa ubos ang mensahe sa problema ug pangitaon gihapon nako kini.",
    },
    "Reading screenshots needs the AI feature, which is not available right now (or the limit for this visit was reached). Type the error message below and I will still look it up.": {
        "tl": "Kailangan ang kakayahan ng AI para mabasa ang larawan ng iskrin, pero hindi ito magagamit ngayon o naabot na ang hangganan para sa pagbisitang ito. Isulat sa ibaba ang mensahe ng problema at hahanapin ko pa rin ito.",
        "ceb": "Kinahanglan ang gamit sa AI aron mabasa ang hulagway sa iskrin, apan dili kini magamit karon o naabot na ang utlanan niining pagbisita. Isulat sa ubos ang mensahe sa problema ug pangitaon gihapon nako kini.",
    },
    "I could not find any error text in that screenshot. Describe what you see below.": {
        "tl": "Wala akong nakitang mensahe ng problema sa larawan ng iskrin. Ilarawan sa ibaba ang nakikita mo.",
        "ceb": "Wala koy nakitang mensahe sa problema sa hulagway sa iskrin. Ihulagway sa ubos ang imong nakita.",
    },
    "or": {"tl": "o", "ceb": "o"},
    "Type the error message": {"tl": "Isulat ang mensahe ng problema", "ceb": "Isulat ang mensahe sa problema"},
    "(optional with a screenshot)": {"tl": "(opsyonal kung may larawan)", "ceb": "(opsyonal kon adunay hulagway)"},
    "Example: DNS_PROBE_FINISHED_NO_INTERNET": {"tl": "Halimbawa: DNS_PROBE_FINISHED_NO_INTERNET", "ceb": "Pananglitan: DNS_PROBE_FINISHED_NO_INTERNET"},
    "Before uploading, cover passwords and other private information. The screenshot is sent to an AI service to read the error and is not saved on this site.": {
        "tl": "Bago ipadala ang larawan, takpan ang mga password at iba pang pribadong impormasyon. Ipinadadala ito sa serbisyong gumagamit ng AI upang basahin ang mensahe ng problema at hindi ito itinatago ng serbisyong ito.",
        "ceb": "Sa dili pa ipadala ang hulagway, tabuni ang mga password ug uban pang pribadong impormasyon. Ipadala kini sa serbisyong mogamit og AI aron basahon ang mensahe sa problema, ug dili kini tipigan niining serbisyo.",
    },
}


def get_language():
    language = session.get("language", "en")
    return language if language in LANGUAGE_LABELS else "en"


def translate(message):
    """Translate a catalog phrase; unknown or untranslated phrases remain in English."""
    language = get_language()
    if language == "en":
        return message
    return TRANSLATIONS.get(message, {}).get(language, message)


def language_instruction(language):
    return {
        "tl": "Filipino (Tagalog)",
        "ceb": "Cebuano (Bisaya)",
    }.get(language, "English")


def language_response_rule(language, preserved_fields=()):
    """Return a strict output-language contract for AI prompts.

    Machine-readable enum values and explicitly preserved source text are exempt;
    all explanatory prose must use the selected language without code-switching.
    """
    language = language if language in LANGUAGE_LABELS else "en"
    exempt = ", ".join(preserved_fields) if preserved_fields else "none"
    if language == "tl":
        target = "natural Filipino (Tagalog)"
    elif language == "ceb":
        target = "natural Cebuano (Bisaya)"
    else:
        target = "natural English"
    return (
        f"STRICT RESPONSE LANGUAGE: Write every user-facing explanatory text field entirely in {target}. "
        "Do not answer in another language, translate only part of the explanation, or mix English with "
        "the selected local language. Keep code, standard technical identifiers, product names, "
        f"machine-readable enum values, and these explicitly preserved fields unchanged: {exempt}. "
        "Before returning the result, check every natural-language field against this requirement."
    )
