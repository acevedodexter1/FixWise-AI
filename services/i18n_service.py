"""Small, local translation catalog for the user-facing interface."""
import re

from flask import session

LANGUAGE_LABELS = {
    "en": "English",
    "tl": "Filipino (Tagalog)",
    "ceb": "Bisaya (Cebuano)",
}

# Distinctive function words, not shared words like "ko" or "lang", decide the language
# of a free-text problem. A longer marker is a stronger clue than a one-letter one.
_LANGUAGE_MARKERS = {
    "tl": (
        "ang", "ng", "ako", "siya", "natin", "po", "ano", "paano", "bakit", "hindi",
        "walang", "nasa", "para", "mga", "yung", "niya", "naman", "daw", "talaga",
        "bigla", "biglang", "nalang", "habang", "ginagamit", "tapos", "ayaw", "bumukas",
        "nagpapakita", "ipinapakita", "nagkakarga", "sabihin", "pumili", "kailangan",
        "maaari", "pa rin",
    ),
    "ceb": (
        "walay", "dili", "unsa", "ngano", "unsaon", "kanus-a", "kini", "kana", "karon",
        "gihapon", "nimo", "nato", "og", "kay", "mahimo", "kinahanglan", "isulti",
        "sulayi", "pilia", "kagamitan", "pinulongan", "hulagway", "tingog", "hinay",
        "dugay", "gigamit", "samtang", "dayon", "akong",
    ),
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
    "No account is needed to get started.": {
        "tl": "Mag-sign in gamit ang iyong workspace account para magsimula.",
        "ceb": "Pag-sign in gamit ang imong workspace account aron magsugod.",
    },
    "Your account keeps your troubleshooting sessions together.": {
        "tl": "Nasa iisang account ang mga troubleshooting session mo.",
        "ceb": "Magkahiusa sa imong account ang mga sesyon sa troubleshooting.",
    },
    "Sign in with your account so your sessions and devices stay in one place.": {
        "tl": "Mag-sign in para nasa iisang account ang mga session at device mo.",
        "ceb": "Pag-sign in aron magkahiusa sa imong account ang mga sesyon ug device.",
    },
    "Sign in or create an account to keep your saved sessions together.": {
        "tl": "Mag-sign in o gumawa ng account para magkakasama ang mga naka-save mong session.",
        "ceb": "Pag-sign in o paghimo og account aron magkahiusa ang imong natipig nga mga sesyon.",
    },
    "Your choices are kept with your account.": {
        "tl": "Naka-save sa account mo ang mga pinili mo.",
        "ceb": "Gitipigan sa imong account ang imong mga gipili.",
    },
    "Conversations": {"tl": "Mga pag-uusap", "ceb": "Mga panag-istoryahanay"},
    "Start a new troubleshooting chat": {
        "tl": "Magsimula ng bagong troubleshooting chat",
        "ceb": "Magsugod og bag-ong troubleshooting chat",
    },
    "New": {"tl": "Bago", "ceb": "Bag-o"},
    "Saved chats": {"tl": "Mga naka-save na pag-uusap", "ceb": "Mga natipig nga panag-istoryahanay"},
    "Your saved troubleshooting chats will appear here.": {
        "tl": "Lalabas dito ang mga naka-save mong troubleshooting chat.",
        "ceb": "Makita dinhi ang imong mga natipig nga troubleshooting chat.",
    },
    "View all history": {"tl": "Tingnan ang buong history", "ceb": "Tan-awa ang tibuok history"},
    "Saved conversation": {"tl": "Naka-save na pag-uusap", "ceb": "Natipig nga panag-istoryahanay"},
    "No steps were recorded in this conversation.": {
        "tl": "Walang natalang hakbang sa pag-uusap na ito.",
        "ceb": "Walay natala nga lakang sa kini nga panag-istoryahanay.",
    },
    "Untitled problem": {"tl": "Walang pamagat na problema", "ceb": "Walay pamagat nga problema"},
    "In progress": {"tl": "Isinasagawa", "ceb": "Gipadayon"},
    "Referred": {"tl": "Inirerekomenda ang tulong", "ceb": "Girekomenda ang tabang"},
    "Not finished": {"tl": "Hindi tapos", "ceb": "Wala pa matapos"},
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
    "Did the sound stop after you plugged in or removed headphones, speakers or a Bluetooth device?": {
        "tl": "Nawala ba ang tunog matapos mong magsaksak o magtanggal ng headphones, speaker, o Bluetooth device?",
        "ceb": "Nawala ba ang tingog human nimo mosaksak o motangtang og headphones, speaker, o Bluetooth device?",
    },
    "Windows sends sound to one output device at a time, and changes in connected devices can switch it.": {
        "tl": "Isang output device lang ang pinaggagalingan ng tunog ng Windows. Kapag nagbago ang mga nakakabit na device, puwedeng mapalitan ito.",
        "ceb": "Usa ra ka output device ang padad-an og tingog sa Windows. Kung mausab ang mga nakakonektang device, mahimo usab kini mausab.",
    },
    "Yes": {"tl": "Oo", "ceb": "Oo"},
    "No": {"tl": "Hindi", "ceb": "Dili"},
    "Is the microphone missing in every app, or only one?": {
        "tl": "Hindi ba makita ang mikropono sa lahat ng app, o sa iisang app lang?",
        "ceb": "Dili ba makita ang mikropono sa tanang app, o sa usa ra ka app?",
    },
    "Only one app": {"tl": "Sa iisang app lang", "ceb": "Sa usa ra ka app"},
    "Every app": {"tl": "Sa lahat ng app", "ceb": "Sa tanang app"},
    "I am not sure": {"tl": "Hindi ako sigurado", "ceb": "Dili ko sigurado"},
    "Does the microphone appear under Settings > System > Sound > Input?": {
        "tl": "Nakikita ba ang mikropono sa Settings > System > Sound > Input?",
        "ceb": "Makita ba ang mikropono sa Settings > System > Sound > Input?",
    },
    "Yes, it appears": {"tl": "Oo, nakikita ito", "ceb": "Oo, makita kini"},
    "No, it is missing": {"tl": "Hindi, hindi ito nakikita", "ceb": "Dili, dili kini makita"},
    "I cannot check right now": {
        "tl": "Hindi ko ito masuri ngayon",
        "ceb": "Dili nako kini masusi karon",
    },
    "This checks whether Windows detects the microphone before troubleshooting an individual app.": {
        "tl": "Sinusuri nito kung nakikita ng Windows ang mikropono bago ayusin ang isang app.",
        "ceb": "Gisusi niini kung makita ba sa Windows ang mikropono una sulbaron ang usa ka app.",
    },
    "Check whether Windows lists the microphone device": {
        "tl": "Tingnan kung nakalista sa Windows ang mikropono",
        "ceb": "Susiha kung gilista sa Windows ang mikropono",
    },
    "If it is an external microphone, reconnect it and try another available port. Then open Device Manager and look under Audio inputs and outputs. Note whether the microphone appears or has a warning icon; do not uninstall it.": {
        "tl": "Kung panlabas na mikropono ito, ikabit ulit at subukan sa ibang port. Buksan ang Device Manager at tingnan sa Audio inputs and outputs. Itala kung lumilitaw ang mikropono o may warning icon; huwag itong i-uninstall.",
        "ceb": "Kung external nga mikropono kini, ikonektar pag-usab ug sulayi sa laing port. Ablihi ang Device Manager ug tan-awa ang Audio inputs and outputs. Isulat kung makita ang mikropono o adunay warning icon; ayaw kini i-uninstall.",
    },
    "This separates a connection or device-detection issue from an app setting.": {
        "tl": "Malalaman dito kung koneksyon o pagkakita ng device ang problema, sa halip na setting ng app.",
        "ceb": "Mailhan niini kung koneksyon o pagkakita sa device ang problema, dili setting sa app.",
    },
    "The microphone should appear in Windows input settings after a successful reconnection.": {
        "tl": "Dapat lumitaw ang mikropono sa Windows input settings kapag maayos na itong naikabit ulit.",
        "ceb": "Kinahanglan makita ang mikropono sa Windows input settings human kini makonektar pag-usab.",
    },
    "Windows still does not list the microphone after the safe connection check. A driver, device setting or hardware issue may need further diagnosis.": {
        "tl": "Hindi pa rin nakalista sa Windows ang mikropono matapos suriin ang koneksyon. Maaaring kailanganing suriin pa ang driver, setting ng device, o hardware.",
        "ceb": "Wala gihapon gilista sa Windows ang mikropono human sa luwas nga pagsusi sa koneksyon. Basin kinahanglan susihon pa ang driver, setting sa device, o hardware.",
    },
    "Microphone device or connection issue": {
        "tl": "Problema sa mikropono o koneksyon nito",
        "ceb": "Problema sa mikropono o sa koneksyon niini",
    },
    "Audio input driver or Windows device setting": {
        "tl": "Audio input driver o setting ng device sa Windows",
        "ceb": "Audio input driver o setting sa device sa Windows",
    },
    "Microphone hardware fault": {
        "tl": "Sira sa hardware ng mikropono",
        "ceb": "Guba sa hardware sa mikropono",
    },
    "Does your computer say it is connected to Wi-Fi?": {
        "tl": "Sinasabi ba ng computer mo na nakakonekta ito sa Wi-Fi?",
        "ceb": "Nag-ingon ba ang computer nga konektado kini sa Wi-Fi?",
    },
    "This separates a problem connecting from a problem after connecting.": {
        "tl": "Malalaman dito kung problema ang pagkonekta o kung ano ang nangyayari matapos makakonekta.",
        "ceb": "Mailhan niini kung problema ang pagkonekta o ang nahitabo human makakonekta.",
    },
    "Yes, it says connected": {"tl": "Oo, sinasabing nakakonekta", "ceb": "Oo, nag-ingon nga konektado"},
    "No, it is not connected": {"tl": "Hindi, hindi ito nakakonekta", "ceb": "Dili, dili kini konektado"},
    "Can your phone or another device use the internet on the same Wi-Fi?": {
        "tl": "Nakakagamit ba ng internet ang phone mo o ibang device sa parehong Wi-Fi?",
        "ceb": "Maka-internet ba ang imong phone o laing device sa maong Wi-Fi?",
    },
    "If other devices work, the problem is likely on this computer. If they don't, it is likely the router or internet service.": {
        "tl": "Kung gumagana ang ibang device, malamang computer na ito ang may problema. Kung hindi, posibleng router o internet service ang dahilan.",
        "ceb": "Kung mogana ang ubang device, lagmit kini nga computer ang problema. Kung dili, lagmit router o internet service ang hinungdan.",
    },
    "Yes, they work": {"tl": "Oo, gumagana ang mga ito", "ceb": "Oo, mogana sila"},
    "No, they don't work either": {
        "tl": "Hindi, hindi rin gumagana ang mga ito",
        "ceb": "Dili, dili usab sila mogana",
    },
    "I can't check right now": {
        "tl": "Hindi ko masuri ngayon",
        "ceb": "Dili nako masusi karon",
    },
    "Clear your computer's saved website connection information": {
        "tl": "I-clear ang naka-save na impormasyon ng koneksyon sa website ng computer",
        "ceb": "Hawani ang na-save nga impormasyon sa koneksyon sa website sa computer",
    },
    "Click Start, type cmd and press Enter to open Command Prompt. Type ipconfig /flushdns and press Enter.": {
        "tl": "I-click ang Start, i-type ang cmd, at pindutin ang Enter para buksan ang Command Prompt. I-type ang ipconfig /flushdns at pindutin ulit ang Enter.",
        "ceb": "I-click ang Start, i-type ang cmd ug pindota ang Enter aron ablihan ang Command Prompt. I-type ang ipconfig /flushdns ug pindota pag-usab ang Enter.",
    },
    "Your computer remembers where websites are. If a saved entry is wrong, sites will not load even though you are connected.": {
        "tl": "Tinatandaan ng computer mo kung saan matatagpuan ang mga website. Kapag mali ang naka-save na tala, hindi magbubukas ang mga site kahit nakakonekta ka.",
        "ceb": "Nahinumdom ang computer kung asa makita ang mga website. Kung sayop ang na-save nga tala, dili mo-load ang mga site bisan konektado ka.",
    },
    "A message saying the DNS Resolver Cache was flushed. Try opening a website afterwards.": {
        "tl": "Dapat lumabas ang mensaheng na-flush ang DNS Resolver Cache. Subukang magbukas ng website pagkatapos.",
        "ceb": "Kinahanglan mogawas ang mensahe nga na-flush ang DNS Resolver Cache. Sulayi pag-abli og website pagkahuman.",
    },
    "ipconfig /flushdns clears the local DNS resolver cache, so names are looked up again.": {
        "tl": "Nililinis ng ipconfig /flushdns ang lokal na DNS resolver cache para muling hanapin ang mga pangalan ng website.",
        "ceb": "Gilimpyohan sa ipconfig /flushdns ang lokal nga DNS resolver cache aron pangitaon pag-usab ang mga ngalan sa website.",
    },
    "A temporary DNS problem.": {
        "tl": "Pansamantalang problema sa DNS.",
        "ceb": "Temporaryong problema sa DNS.",
    },
    "DNS works like a phonebook that turns a website name into an IP address. Your computer saves recent answers, and a bad saved entry can stop websites from loading.": {
        "tl": "Parang phonebook ang DNS na nag-uugnay ng pangalan ng website sa IP address. Sine-save ng computer ang mga sagot; kapag mali ang naka-save, maaaring hindi mag-load ang mga website.",
        "ceb": "Sama kini og phonebook nga nagdugtong sa ngalan sa website ug IP address. Gitipigan sa computer ang bag-ong mga tubag; kung sayop ang na-save, mahimong dili mo-load ang mga website.",
    },
    "Which best describes the problem: one app hangs, the whole computer freezes, or the computer restarts by itself?": {
        "tl": "Alin ang pinakatugma sa problema: nagha-hang ang isang app, nagye-yelo ang buong computer, o kusa itong nagre-restart?",
        "ceb": "Unsa ang pinakatukma sa problema: mohunong ang usa ka app, mo-freeze ang tibuok computer, o mo-restart kini nga siya ra?",
    },
    "An app-only hang, a whole-system freeze, and an unexpected restart need different checks.": {
        "tl": "Magkakaiba ang pagsusuri para sa app na nagha-hang, buong system na nagyeyelo, at kusang pag-restart.",
        "ceb": "Lahi-lahi ang pagsusi sa app nga mohunong, sa tibuok system nga mo-freeze, ug sa kalit nga pag-restart.",
    },
    "Only one app hangs or stops responding": {
        "tl": "Isang app lang ang nagha-hang o hindi sumasagot",
        "ceb": "Usa ra ka app ang mohunong o dili motubag",
    },
    "The whole computer freezes or stops responding": {
        "tl": "Nagye-yelo o hindi sumasagot ang buong computer",
        "ceb": "Mo-freeze o dili motubag ang tibuok computer",
    },
    "It restarts unexpectedly": {
        "tl": "Hindi inaasahang nagre-restart ito",
        "ceb": "Mo-restart kini nga wala damha",
    },
    "Check volume and mute": {
        "tl": "Suriin ang volume at mute",
        "ceb": "Susiha ang volume ug mute",
    },
    "Click the speaker icon near the clock. Make sure the volume is up and not muted, then open the volume mixer and check the app you are using is not turned down.": {
        "tl": "I-click ang speaker icon malapit sa orasan. Taasan ang volume at tiyaking hindi naka-mute. Buksan ang volume mixer at tingnan kung hindi mahina ang volume ng app na ginagamit mo.",
        "ceb": "I-click ang speaker icon duol sa orasan. Siguroa nga taas ang volume ug dili naka-mute. Ablihi ang volume mixer ug susiha kung wala ba gipaubos ang volume sa imong gigamit nga app.",
    },
    "Master volume and per-app volume are separate, so one can be silent while the other is fine.": {
        "tl": "Magkahiwalay ang master volume at volume ng bawat app, kaya maaaring mahina ang isa kahit maayos ang isa pa.",
        "ceb": "Lahi ang master volume ug volume sa matag app, busa mahimong hilom ang usa bisan maayo ang pikas.",
    },
    "You should see the volume level change as you move the slider.": {
        "tl": "Dapat magbago ang antas ng volume habang ginagalaw mo ang slider.",
        "ceb": "Kinahanglan mausab ang lebel sa volume samtang imong lihokon ang slider.",
    },
    "Volume muted or an app turned down.": {
        "tl": "Naka-mute ang volume o mahina ang volume ng isang app.",
        "ceb": "Naka-mute ang volume o gipaubos ang volume sa usa ka app.",
    },
    "Windows has a master volume, a volume for each app, and sometimes a hardware mute key. Any of them can silence sound.": {
        "tl": "May master volume ang Windows, volume para sa bawat app, at minsan ay hardware mute key. Alinman dito ang puwedeng magpatigil ng tunog.",
        "ceb": "Adunay master volume ang Windows, volume sa matag app, ug usahay hardware mute key. Bisan asa niini mahimong mopahilom sa tingog.",
    },
    "When the whole computer freezes, does Ctrl+Alt+Delete open the Windows security screen?": {
        "tl": "Kapag nag-freeze ang buong computer, nabubuksan ba ng Ctrl+Alt+Delete ang Windows security screen?",
        "ceb": "Kung mo-freeze ang tibuok computer, maablihan ba sa Ctrl+Alt+Delete ang Windows security screen?",
    },
    "If Windows still responds to the security screen, a running process may be involved; a fully unresponsive system needs further help.": {
        "tl": "Kung tumutugon pa ang Windows sa security screen, maaaring may prosesong naka-hang. Kung wala nang tugon ang buong system, kailangan pa itong masuri.",
        "ceb": "Kung motubag pa ang Windows sa security screen, basin adunay proseso nga nagbara. Kung dili na motubag ang tibuok system, kinahanglan pa kini susihon.",
    },
    "Find what is using your resources": {
        "tl": "Alamin kung ano ang gumagamit ng mga resource ng computer",
        "ceb": "Susiha kung unsay naggamit sa mga resource sa computer",
    },
    "Press Ctrl+Shift+Esc and open Processes. Click the CPU, Memory and Disk headings to sort. If one ordinary app uses most of a resource, save your work and close it.": {
        "tl": "Pindutin ang Ctrl+Shift+Esc at buksan ang Processes. I-click ang CPU, Memory, at Disk para ayusin ayon sa paggamit. Kung isang karaniwang app ang gumagamit ng halos lahat ng resource, i-save ang ginagawa mo at isara ito.",
        "ceb": "Pindota ang Ctrl+Shift+Esc ug ablihi ang Processes. I-click ang CPU, Memory, ug Disk aron ihan-ay sumala sa paggamit. Kung usa ka ordinaryong app ang naggamit sa kadaghanan sa resource, i-save ang imong trabaho ug isira kini.",
    },
    "This shows which resource is the bottleneck.": {
        "tl": "Ipinapakita nito kung aling resource ang nagpapabagal sa computer.",
        "ceb": "Ipakita niini kung unsang resource ang naghinungdan sa kahinay sa computer.",
    },
    "The busiest apps appear at the top of the list.": {
        "tl": "Lalabas sa itaas ng listahan ang mga app na pinakamaraming gumagamit ng resource.",
        "ceb": "Makita sa ibabaw sa lista ang mga app nga pinakadaghan mogamit sa resource.",
    },
    "One app or background process using most of the CPU, memory or disk.": {
        "tl": "Isang app o background process ang gumagamit ng halos lahat ng CPU, memory, o disk.",
        "ceb": "Usa ka app o background process ang naggamit sa kadaghanan sa CPU, memory, o disk.",
    },
    "Task Manager shows CPU, RAM and disk use per process. A single runaway process can slow the whole system.": {
        "tl": "Ipinapakita ng Task Manager ang paggamit ng CPU, RAM, at disk ng bawat proseso. Kayang pabagalin ng isang prosesong sobra ang paggamit ang buong system.",
        "ceb": "Ipakita sa Task Manager ang paggamit sa CPU, RAM, ug disk sa matag proseso. Ang usa ka prosesong sobra mogamit mahimong mopahinay sa tibuok system.",
    },
    "Answer in your own words": {"tl": "Sagutin gamit ang sarili mong mga salita", "ceb": "Tubaga gamit ang kaugalingong mga pulong"},
    "Type your answer here...": {"tl": "I-type ang sagot mo rito...", "ceb": "I-type ang imong tubag dinhi..."},
    "Type your answer here. Enter sends, Shift+Enter adds a line.": {
        "tl": "I-type ang sagot mo rito. Pindutin ang Enter para ipadala, Shift+Enter para sa bagong linya.",
        "ceb": "I-type ang imong tubag dinhi. Pinduta ang Enter para ipadala, Shift+Enter para sa bagong linya.",
    },
    "Send": {"tl": "Ipadala", "ceb": "Ipadala"},
    "Use microphone to dictate": {"tl": "Gamitin ang mikropono para magsalita", "ceb": "Gamita ang mikropono aron mosulti"},
    "Your browser may process microphone audio. alalAI receives only the transcript when you press Send.": {
        "tl": "Maaaring iproseso ng browser ang tunog mula sa mikropono. Teksto lang ang matatanggap ng alalAI kapag pinindot mo ang Ipadala.",
        "ceb": "Mahimong iproseso sa browser ang tingog gikan sa mikropono. Teksto ra ang madawat sa alalAI kon mopindot ka sa Ipadala.",
    },
    "Listening...": {"tl": "Nakikinig...", "ceb": "Namati..."},
    "Speech added. Review it, then send your reply.": {
        "tl": "Naidagdag ang sinabi mo. Suriin ito bago ipadala.",
        "ceb": "Nadugang ang imong gisulti. Susiha una kini sa dili pa ipadala.",
    },
    "No speech was detected. Try again or type your reply.": {
        "tl": "Walang narinig na salita. Subukan ulit o i-type ang sagot mo.",
        "ceb": "Walay nadungog nga gisulti. Sulayi pag-usab o i-type ang tubag.",
    },
    "Speech input failed. Please type your reply instead.": {
        "tl": "Hindi gumana ang voice input. I-type na lang ang sagot mo.",
        "ceb": "Wala mogana ang voice input. I-type na lang ang tubag.",
    },
    "Microphone access was denied. You can type your reply instead.": {
        "tl": "Hindi pinayagan ang access sa mikropono. Maaari mong i-type ang sagot mo.",
        "ceb": "Wala tugoti ang paggamit sa mikropono. Mahimo nimong i-type ang tubag.",
    },
    "Voice input is not supported by this browser. You can type your reply.": {
        "tl": "Hindi suportado ng browser na ito ang voice input. Maaari mong i-type ang sagot mo.",
        "ceb": "Dili suportado sa browser ang voice input. Mahimo nimong i-type ang tubag.",
    },
    "Use microphone to describe the problem": {
        "tl": "Gamitin ang mikropono para ilarawan ang problema",
        "ceb": "Gamita ang mikropono aron ihulagway ang problema",
    },
    "Speech added. Review it, then start troubleshooting.": {
        "tl": "Naidagdag ang sinabi mo. Suriin ito bago magsimula.",
        "ceb": "Nadugang ang imong gisulti. Susiha una kini sa dili pa magsugod.",
    },
    "No speech was detected. Try again or type the problem.": {
        "tl": "Walang narinig na salita. Subukan ulit o i-type ang problema.",
        "ceb": "Walay nadungog nga gisulti. Sulayi pag-usab o i-type ang problema.",
    },
    "Speech input failed. Please type the problem instead.": {
        "tl": "Hindi gumana ang voice input. I-type na lang ang problema.",
        "ceb": "Wala mogana ang voice input. I-type na lang ang problema.",
    },
    "Microphone access was denied. You can type the problem instead.": {
        "tl": "Hindi pinayagan ang access sa mikropono. Maaari mong i-type ang problema.",
        "ceb": "Wala tugoti ang paggamit sa mikropono. Mahimo nimong i-type ang problema.",
    },
    "Voice input is not supported by this browser. You can type the problem instead.": {
        "tl": "Hindi suportado ng browser na ito ang voice input. Maaari mong i-type ang problema.",
        "ceb": "Dili suportado sa browser ang voice input. Mahimo nimong i-type ang problema.",
    },
    "Your browser may process microphone audio. alalAI receives only the transcript when you press Start troubleshooting.": {
        "tl": "Maaaring iproseso ng browser ang tunog mula sa mikropono. Teksto lang ang matatanggap ng alalAI kapag pinindot mo ang Simulan ang pag-aayos ng problema.",
        "ceb": "Mahimong iproseso sa browser ang tingog gikan sa mikropono. Teksto ra ang madawat sa alalAI kon mopindot ka sa Sugdi ang pagsulbad sa problema.",
    },
    "I couldn't match that to an answer. Please rephrase it or choose one of the buttons.": {
        "tl": "Hindi ko matukoy ang sagot. Pakiiba ang pagkakasabi o pumili sa mga button.",
        "ceb": "Wala nako masabti ang tubag. Isulti kini sa laing paagi o pagpili sa usa sa mga button.",
    },
    "Free-form replies need AI enabled. Please choose one of the buttons.": {
        "tl": "Kailangan naka-on ang AI para maunawaan ang sagot na isusulat mo. Pumili muna sa mga button.",
        "ceb": "Kinahanglan naka-on ang AI aron masabtan ang imong gisulat. Pagpili una sa usa sa mga button.",
    },
    "I couldn't process that reply right now. Please try again or choose one of the buttons.": {
        "tl": "Hindi ko maproseso ang sagot ngayon. Subukan ulit o pumili sa mga button.",
        "ceb": "Dili nako maproseso ang tubag karon. Sulayi pag-usab o pagpili sa usa sa mga button.",
    },
    "Type a reply or choose one of the answer buttons.": {
        "tl": "Mag-type ng sagot o pumili sa mga button.",
        "ceb": "Pag-type og tubag o pagpili sa usa sa mga button.",
    },
    "Please keep your reply to 500 characters or fewer.": {
        "tl": "Hanggang 500 character lang dapat ang sagot mo.",
        "ceb": "Dili molapas sa 500 ka karakter ang imong tubag.",
    },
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
    "Router brand": {"tl": "Brand ng router", "ceb": "Brand sa router"},
    "Choose a router brand": {"tl": "Pumili ng brand ng router", "ceb": "Pilia ang brand sa router"},
    "Router model": {"tl": "Model ng router", "ceb": "Model sa router"},
    "For example: Archer AX1800": {"tl": "Halimbawa: Archer AX1800", "ceb": "Pananglitan: Archer AX1800"},
    "Router brands and models are shown here — laptop models are not reused.": {
        "tl": "Dito lumalabas ang brand at model ng router — hindi ginagamit ang model ng laptop.",
        "ceb": "Dinhi makita ang brand ug model sa router — dili gamiton ang model sa laptop.",
    },
    "Choose a router brand from the list before troubleshooting.": {
        "tl": "Pumili muna ng brand ng router sa listahan bago magsimula.",
        "ceb": "Pilia una ang brand sa router sa listahan sa dili pa magsugod.",
    },
    "Enter the router model before troubleshooting.": {
        "tl": "Ilagay ang model ng router bago magsimula.",
        "ceb": "Isulod ang model sa router sa dili pa magsugod.",
    },
    "Describe the Wi-Fi or router problem first, for example: no internet or Wi-Fi will not connect.": {
        "tl": "Ilarawan muna ang problema sa Wi-Fi o router, halimbawa: walang internet o hindi makakonekta ang Wi-Fi.",
        "ceb": "Ihulagway una ang problema sa Wi-Fi o router, pananglitan: walay internet o dili makakonekta ang Wi-Fi.",
    },
    "Free-form answers are unavailable right now. Use the buttons above to answer.": {
        "tl": "Pansamantalang hindi available ang vouch answer. Gamitin ang mga button sa itaas.",
        "ceb": "Wala pa magamit ang tubag sa kaugalingong pulong karon. Gamita ang mga button sa ibabaw.",
    },
    "New step ready": {"tl": "May bagong hakbang", "ceb": "Adunay bag-ong lakang"},
    "Is the router powered on, with its Wi-Fi and internet lights on?": {
        "tl": "Naka-on ba ang router, kasama ang ilaw ng Wi-Fi at internet?",
        "ceb": "Naka-on ba ang router, apil ang suga sa Wi-Fi ug internet?",
    },
    "This checks the router itself before asking about computers or phones.": {
        "tl": "Sinusuri nito ang router bago ang computer o phone.",
        "ceb": "Gisusi niini ang router sa dili pa ang computer o phone.",
    },
    "Yes, the lights look normal": {"tl": "Oo, normal ang ilaw", "ceb": "Oo, normal ang suga"},
    "No, a light is off or missing": {"tl": "Hindi, may ilaw na patay o nawala", "ceb": "Dili, adunay suga nga patay o nawala"},
    "Can another device use the same Wi-Fi and open a website?": {
        "tl": "Magagamit ba ng ibang device ang parehong Wi-Fi at makabukas ng website?",
        "ceb": "Magamit ba sa laing device ang samang Wi-Fi ug makabukas og website?",
    },
    "If other devices work, the router is online and the problem is with one device. If none work, the router or provider needs checking.": {
        "tl": "Kung gumagana ang ibang device, online ang router at isang device lang ang may problema. Kung lahat ay hindi gumagana, ang router o provider ang susuriin.",
        "ceb": "Kon mogana ang ubang device, online ang router ug usa ka device ray problema. Kon tanan dili mogana, ang router o provider ang susihon.",
    },
    "Yes, other devices work": {"tl": "Oo, gumagana ang ibang device", "ceb": "Oo, mogana ang ubang device"},
    "No, every device fails": {"tl": "Hindi, lahat ay hindi gumagana", "ceb": "Dili, tanan dili mogana"},
    "I can't check right now": {"tl": "Hindi ko macheck ngayon", "ceb": "Dili nako masusi karon"},
    "Check the router's power and cables": {
        "tl": "Suriin ang kuryente at cable ng router",
        "ceb": "Susiha ang kuryente ug cable sa router",
    },
    "Make sure the router and modem (if separate) are plugged into a working wall outlet. Check that the power light is on and the cables are seated. If the router is very hot, smells burnt or is damaged, stop and get professional help.": {
        "tl": "Tiyaking nakasaksak ang router at modem (kung hiwalay) sa gumaganang saksakan. Suriing naka-on ang power light at maayos ang mga cable. Kung sobrang init, may amoy sunog, o damaged ang router, huminto at humingi ng tulong sa technician.",
        "ceb": "Siguroha nga naka-plug ang router ug modem (kon bulag) sa nagagamit nga saksakan. Susiha nga naka-on ang power light ug maayo ang mga cable. Kon init kaayo, baho og sunog, o nadaot ang router, hunong ug pangayo og tabang sa technician.",
    },
    "A loose power or internet cable stops the router before any device can connect.": {
        "tl": "Ang maluwag na power o internet cable ay pumipigil sa router bago makakonekta ang kahit anong device.",
        "ceb": "Ang luag nga power o internet cable makapugong sa router sa dili pa makakonekta ang bisan unsang device.",
    },
    "The power light is on and the internet or WAN light is not red.": {
        "tl": "Naka-on ang power light at hindi pula ang internet o WAN light.",
        "ceb": "Naka-on ang power light ug dili pula ang internet o WAN light.",
    },
    "General power and cable check; no manufacturer-specific source is cited for this step.": {
        "tl": "Pangkalahatang pagsuri sa kuryente at cable; walang partikular na source ng manufacturer para sa hakbang na ito.",
        "ceb": "Kinatibuk-ang pagsusi sa kuryente ug cable; walang piho nga tinubdan sa tiggama alang niini nga lakang.",
    },
    "The router had lost power or had a loose cable.": {
        "tl": "Nawalan ng kuryente ang router o may maluwag na cable.",
        "ceb": "Nawala og kuryente ang router o adunay luag nga cable.",
    },
    "A router needs power and a working internet line before any Wi-Fi device can connect.": {
        "tl": "Kailangan ng router ang kuryente at gumaganang internet line bago makakonekta ang anumang Wi-Fi device.",
        "ceb": "Kinahanglan sa router ang kuryente ug nagagamit nga internet line sa dili pa makakonekta ang bisan unsang Wi-Fi device.",
    },
    "Restart the router and modem": {"tl": "I-restart ang router at modem", "ceb": "I-restart ang router ug modem"},
    "Unplug the router (and the modem, if it is separate) for 30 seconds, plug it back in, and wait about 2 minutes for the lights to settle.": {
        "tl": "I-unplug ang router (at ang modem, kung hiwalay) ng 30 segundo, isaksak ulit, at maghintay ng mga 2 minuto hanggang mag-stabilize ang ilaw.",
        "ceb": "I-unplug ang router (ug ang modem, kon bulag) og 30 ka segundo, isaksak pag-usab, ug paghulat og mga 2 ka minuto hangtod mohunong ang suga.",
    },
    "Routers can get stuck after running for a long time. Restarting makes them reconnect to your internet provider.": {
        "tl": "Maaaring mag-stuck ang router pagkatagal ng operasyon. Ang pag-restart ay nagpapakonekta ulit ito sa internet provider.",
        "ceb": "Mahimong ma-stuck ang router human og dugay nga operasyon. Ang pag-restart makatabang kini nga makakonekta pag-usab sa internet provider.",
    },
    "All devices lose internet for a few minutes, then reconnect.": {
        "tl": "Mawawalan ng internet ang lahat ng device ng ilang minuto, tapos muling kakonekta.",
        "ceb": "Mawad-an og internet ang tanang device og pipila ka minuto, dayon magkonekta pag-usab.",
    },
    "The router works for other devices, so this router flow cannot safely fix that one device. Check that device's own Wi-Fi settings or ask for help.": {
        "tl": "Gumagana ang router sa ibang device, kaya hindi ligtas na ayusin ang isang device sa flow na ito. Suriin ang Wi-Fi settings ng device o humingi ng tulong.",
        "ceb": "Nagagamit ang router sa ubang device, busa dili luwas nga ayuhon kini usa ka device niini nga flow. Susiha ang Wi-Fi settings sa device o pangayo og tabang.",
    },
    "Wrong Wi-Fi password or saved network on that device": {
        "tl": "Maling Wi-Fi password o saved network sa device",
        "ceb": "Sayop nga Wi-Fi password o natipig nga network sa device",
    },
    "That device's Wi-Fi adapter or driver": {
        "tl": "Wi-Fi adapter o driver ng device",
        "ceb": "Wi-Fi adapter o driver sa device",
    },
    "Device-specific network setting": {
        "tl": "Network setting na partikular sa device",
        "ceb": "Network setting nga piho sa device",
    },
    "Wi-Fi & internet": {"tl": "Wi-Fi at internet", "ceb": "Wi-Fi ug internet"},
    "Wi-Fi / internet": {"tl": "Wi-Fi / internet", "ceb": "Wi-Fi / internet"},
    "Slow or freezing": {"tl": "Mabagal o hindi tumutugon", "ceb": "Hinay o kanunayng mohunong og tubag"},
    "No sound": {"tl": "Walang tunog", "ceb": "Walay tingog"},
    "Black screen": {"tl": "Itim na iskrin", "ceb": "Itom nga iskrin"},
    "Blue screen / will not start": {"tl": "Asul na iskrin / ayaw bumukas", "ceb": "Asul nga iskrin / dili moandar"},
    "Not charging": {"tl": "Hindi nagkakarga", "ceb": "Dili magkarga"},
    "Keyboard / mouse": {"tl": "Keyboard / mouse", "ceb": "Keyboard / mouse"},
    "USB device": {"tl": "USB device", "ceb": "USB device"},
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
    "Or describe it in your own words. English, Tagalog or Bisaya is fine.": {
        "tl": "O ilarawan ito sa sarili mong mga salita. Ayos lang ang English, Tagalog, o Bisaya.",
        "ceb": "O ihulagway kini sa imong kaugalingong mga pulong. Okay ra ang English, Tagalog, o Bisaya.",
    },
    "Describe the problem...": {
        "tl": "Ilarawan ang problema...",
        "ceb": "Ihulagway ang problema...",
    },
    "Which device is this about?": {"tl": "Aling kagamitan ito?", "ceb": "Unsa nga kagamitan kini?"},
    "(optional)": {"tl": "(opsyonal)", "ceb": "(opsyonal)"},
    "No saved device": {"tl": "Walang nakaimbak na kagamitan", "ceb": "Walay natipig nga kagamitan"},
    "Add a device": {"tl": "Magdagdag ng kagamitan", "ceb": "Pagdugang og kagamitan"},
    "so your reports can include its details.": {"tl": "para maisama ang mga detalye nito sa mga ulat mo.", "ceb": "aron maapil ang mga detalye niini sa imong mga ulat."},
    "Have an error message?": {"tl": "May mensahe ba ng error?", "ceb": "Aduna bay mensahe sa sayop?"},
    "Sign in required": {"tl": "Kailangan mag-sign in", "ceb": "Kinahanglan mag-sign in"},
    "Sign in to start troubleshooting": {"tl": "Mag-sign in para magsimula ng troubleshooting", "ceb": "Pag-sign in aron magsugod og troubleshooting"},
    "Use your workspace account so your sessions and devices stay in one place.": {
        "tl": "Gamitin ang iyong workspace account para nasa iisang lugar ang mga session at kagamitan mo.",
        "ceb": "Gamita ang imong workspace account aron usa ka lugar ang imong mga sesyon ug kagamitan.",
    },
    "Sign in": {"tl": "Mag-sign in", "ceb": "Pag-sign in"},
    "Create account": {"tl": "Gumawa ng account", "ceb": "Paghimo og account"},
    "Google Workspace sign-in is used when configured; password access is temporary until then.": {
        "tl": "Gagamitin ang Google Workspace sign-in kapag naka-set up na; pansamantala lang ang password access hangga't hindi pa ito naka-configure.",
        "ceb": "Gagamiton ang Google Workspace sign-in kon naka-set up na; temporaryo lang ang password access hangtod ma-configure kini.",
    },
    "This session could not be saved. Please start again.": {
        "tl": "Hindi na-save ang session na ito. Pakisimulan muli.",
        "ceb": "Dili ma-save kini nga sesyon. Palihug pagsugod usab.",
    },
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
    "Which device are you fixing?": {
        "tl": "Aling device ang inaayos mo?",
        "ceb": "Hain nga device ang imong giayo?",
    },
    "Which device is this about?": {
        "tl": "Tungkol sa aling device ito?",
        "ceb": "Mahitungod sa hain nga device kini?",
    },
    "Brand": {"tl": "Brand", "ceb": "Brand"},
    "Model": {"tl": "Modelo", "ceb": "Modelo"},
    "Choose a brand": {"tl": "Pumili ng brand", "ceb": "Pilia ang brand"},
    "For example: ThinkPad E14, Aspire 5": {
        "tl": "Halimbawa: ThinkPad E14, Aspire 5",
        "ceb": "Pananglitan: ThinkPad E14, Aspire 5",
    },
    "For example: ThinkPad E14": {
        "tl": "Halimbawa: ThinkPad E14",
        "ceb": "Pananglitan: ThinkPad E14",
    },
    "We use general guidance plus guidance for this brand only — never another brand.": {
        "tl": "Gagamitin lang namin ang pangkalahatang gabay at gabay para sa brand na ito — hindi sa ibang brand.",
        "ceb": "Gagamiton lang namo ang kinatibuk-ang giya ug giya alang niining brand — dili sa laing brand.",
    },
    "Exact steps can differ by model. Choose “Other / not sure” if you cannot find the brand.": {
        "tl": "Maaaring magkaiba ang eksaktong hakbang bawat modelo. Piliin ang “Iba / hindi sigurado” kung wala ang brand sa listahan.",
        "ceb": "Mahimong magkalain ang eksaktong mga lakang matag modelo. Pilia ang “Uban / dili sigurado” kon wala ang brand sa lista.",
    },
    "Pick a popular model": {
        "tl": "Pumili ng sikat na modelo",
        "ceb": "Pilia ang usa ka sikat nga modelo",
    },
    "Choose a brand, then pick a model from the list or tap its picture.": {
        "tl": "Pumili muna ng brand, pagkatapos pumili ng modelo mula sa listahan o i-tap ang larawan nito.",
        "ceb": "Pilia una ang brand, dayon pagpili og modelo gikan sa lista o i-tap ang hulagway niini.",
    },
    "Model list": {"tl": "Listahan ng modelo", "ceb": "Lista sa mga modelo"},
    "Choose a model": {"tl": "Pumili ng modelo", "ceb": "Pilia ang modelo"},
    "models": {"tl": "mga modelo", "ceb": "mga modelo"},
    "Choose a brand from the picture list": {
        "tl": "Pumili ng brand mula sa listahan ng larawan",
        "ceb": "Pilia ang brand gikan sa lista sa mga hulagway",
    },
    "Official product photo of": {
        "tl": "Opisyal na larawan ng produkto ng",
        "ceb": "Opisyal nga hulagway sa produkto sa",
    },
    "Use this model": {"tl": "Gamitin ang modelong ito", "ceb": "Gamita kini nga modelo"},
    "Official source": {
        "tl": "Opisyal na pinagmulan",
        "ceb": "Opisyal nga tinubdan",
    },
    "View official source for": {
        "tl": "Tingnan ang opisyal na pinagmulan para sa",
        "ceb": "Tan-awa ang opisyal nga tinubdan alang sa",
    },
    "Type the brand and model in the boxes below. Choose “Other / not sure” if you cannot find the brand.": {
        "tl": "I-type ang brand at modelo sa mga kahon sa ibaba. Piliin ang “Iba / hindi sigurado” kung wala ang brand sa listahan.",
        "ceb": "I-type ang brand ug modelo sa mga kahon sa ubos. Pilia ang “Uban / dili sigurado” kon wala ang brand sa lista.",
    },
    "References for this troubleshooting": {
        "tl": "Mga sanggunian para sa pag-aayos na ito",
        "ceb": "Mga tinubdan alang niining pag-ayo",
    },
    "Evidence scope:": {"tl": "Saklaw ng ebidensya:", "ceb": "Sakup sa ebidensya:"},
    "Official pages used in this session. alalAI simplifies the wording; follow the source if anything differs.": {
        "tl": "Mga opisyal na pahinang ginamit sa sesyong ito. Pinasimple ng alalAI ang mga salita; sundin ang pinagmulan kung may pagkakaiba.",
        "ceb": "Mga opisyal nga panid nga gigamit niining sesyona. Gipasimple sa alalAI ang mga pulong; sunda ang tinubdan kon adunay kalainan.",
    },
    "No verified official reference is attached to this session yet. alalAI used general safe checks only; ask the manufacturer or a technician for model-specific steps.": {
        "tl": "Wala pa nasisiguradong opisyal na sanggunian para sa sesyong ito. Pangkalahatang ligtas na pagsusuri lang ang ginamit ng alalAI; tanungin ang tagagawa o technician para sa hakbang na partikular sa modelo.",
        "ceb": "Wala pa mapamatud-an nga opisyal nga tinubdan alang niining sesyona. Kinatibuk-ang luwas nga pagsusi lang ang gigamit sa alalAI; pangutana sa tiggama o technician alang sa mga lakang nga partikular sa modelo.",
    },
    "No verified official reference is attached to this step yet. This is general safe guidance only.": {
        "tl": "Wala pa nasisiguradong opisyal na sanggunian para sa hakbang na ito. Pangkalahatang ligtas na gabay lang ito.",
        "ceb": "Wala pa mapamatud-an nga opisyal nga tinubdan alang niining lakanga. Kinatibuk-ang luwas nga giya lang kini.",
    },
    "Related official page for background, not a verified source for this exact step.": {
        "tl": "Kaugnay na opisyal na pahina para sa konteksto, hindi napatunayang sanggunian para sa eksaktong hakbang na ito.",
        "ceb": "May kalabotan nga opisyal nga panid alang sa konteksto, dili mapamatud-an nga tinubdan alang niining eksaktong lakang.",
    },

    # Decision-tree copy for the common power / blank-screen paths and the "not sure" gate.
    "Troubleshooting": {"tl": "Pag-aayos ng problema", "ceb": "Pagsulbad sa problema"},
    "Step": {"tl": "Hakbang", "ceb": "Lakang"},
    "of": {"tl": "ng", "ceb": "sa"},
    "I'm not sure yet which area this is. Which sounds closest to your problem?": {
        "tl": "Hindi pa ko sigurado kung anong bahagi ito. Alin ang pinakamalapit sa problema mo?",
        "ceb": "Dili pa ko sigurado kung unsang bahin kini. Hain ang pinakasuod sa imong problema?",
    },
    "What happens when you turn the computer on?": {
        "tl": "Ano ang nangyayari kapag binuksan mo ang computer?",
        "ceb": "Unsa ang mahitabo kung i-on nimo ang computer?",
    },
    "Windows can fail to start for different reasons, and each one has its own safe checks.": {
        "tl": "Maaaring hindi mag-start ang Windows dahil sa iba't ibang dahilan, at may sariling ligtas na pagsusuri ang bawat isa.",
        "ceb": "Mahimong dili magsugod ang Windows tungod sa lainlaing hinungdan, ug adunay kaugalingong luwas nga pagsusi ang matag usa.",
    },
    "A blue screen with a sad face, an error message or a stop code": {
        "tl": "Asul na iskrin na may malungkot na mukha, mensahe ng error, o stop code",
        "ceb": "Asul nga iskrin nga may masulob-on nga nawong, mensahe sa sayop, o stop code",
    },
    "'Preparing Automatic Repair', or it keeps restarting again and again": {
        "tl": "'Preparing Automatic Repair', o paulit-ulit itong nagre-restart",
        "ceb": "'Preparing Automatic Repair', o padayon kini nga nagre-restart",
    },
    "A black screen that says 'No bootable device' or 'Operating system not found'": {
        "tl": "Itim na iskrin na may mensaheng 'No bootable device' o 'Operating system not found'",
        "ceb": "Itom nga iskrin nga may mensaheng 'No bootable device' o 'Operating system not found'",
    },
    "Windows opens, but a blue screen or restart happens now and then while I use it": {
        "tl": "Bumukas ang Windows, pero paminsan-minsan may asul na iskrin o restart habang ginagamit ko ito",
        "ceb": "Moabli ang Windows, apan usahay adunay asul nga iskrin o restart samtang gigamit nako kini",
    },
    "The screen is black, but I can see lights or hear the fan": {
        "tl": "Itim ang iskrin, pero nakikita ko ang mga ilaw o naririnig ang bentilador",
        "ceb": "Itom ang iskrin, apan makita nako ang mga suga o madungog ang bentilador",
    },
    "Nothing happens at all, there are no lights": {
        "tl": "Wala talagang nangyayari, walang ilaw",
        "ceb": "Wala gyud mahitabo, walay suga",
    },
    "The laptop powers on briefly, then the light changes or it shuts off again": {
        "tl": "Sandaling bumukas ang laptop, pagkatapos nagbago ang ilaw o nag-off ulit ito",
        "ceb": "Mubo nga pag-on sa laptop, dayon nagbago ang suga o nag-off na usab",
    },
    "For a blank screen, what happens after you press power?": {
        "tl": "Para sa blangkong iskrin, ano ang nangyayari pagkatapos pindutin ang power?",
        "ceb": "Alang sa blangko nga iskrin, unsa ang mahitabo human pindota ang power?",
    },
    "First we need to know whether the laptop stays powered on or shuts off again. The screen checks are different in each case.": {
        "tl": "Kailangan muna nating malaman kung naka-on pa ang laptop o nag-off ulit. Iba ang pagsusuri sa iskrin sa bawat kaso.",
        "ceb": "Kinahanglan una natong masayran kung naka-on pa ang laptop o nag-off na usab. Lainlain ang pagsusi sa iskrin sa matag kaso.",
    },
    "The laptop stays on, but its built-in screen is blank": {
        "tl": "Naka-on ang laptop, pero blangko ang sarili nitong iskrin",
        "ceb": "Naka-on ang laptop, apan blangko ang kaugalingon niyang iskrin",
    },
    "The power light changes or goes off, or the laptop shuts down again": {
        "tl": "Nagbago o nag-off ang ilaw ng power, o nag-shutdown ulit ang laptop",
        "ceb": "Nagbago o nag-off ang suga sa power, o nag-shutdown na usab ang laptop",
    },
    "A separate monitor is blank, but the computer stays on": {
        "tl": "Blangko ang hiwalay na monitor, pero naka-on pa ang computer",
        "ceb": "Blangko ang bulag nga monitor, apan naka-on pa ang computer",
    },
    "Check the power safely": {"tl": "Suriin ang power nang ligtas", "ceb": "Susiha ang power nga luwas"},
    "If the laptop is unusually hot, smells burnt, is smoking, or the battery looks swollen, stop using it and get professional help. Do not keep repeating power attempts.": {
        "tl": "Kung sobrang init ang laptop, may amoy nasunog, may usok, o mukhang namaga ang baterya, ihinto ang paggamit at humingi ng tulong ng propesyonal. Huwag paulit-ulit na subukan ang power.",
        "ceb": "Kung sobra ka init ang laptop, baho og nasunog, may aso, o morag namaga ang baterya, undangi kini og gamit ug pangayo og tabang sa eksperto. Ayaw balik-balika ang pagsulay sa power.",
    },
    "Unplug USB accessories. Check the charger and cable for visible damage; do not use a damaged charger. Press the power button and Caps Lock: if a light responds, the laptop has power. If nothing responds, reconnect the charger to a working outlet and hold the power button for 20 seconds to force a restart. Do not open the laptop or remove an internal battery.": {
        "tl": "I-unplug ang mga USB accessory. Suriin ang charger at cable para sa nakikitang damage; huwag gamitin ang sira nang charger. Pindutin ang power button at Caps Lock: kung may ilaw na tumugon, may kuryente ang laptop. Kung walang tumugon, isaksok muli ang charger sa gumagana nang outlet at hawakan ang power button nang 20 segundo para pilitin ang restart. Huwag buksan ang laptop o tanggalin ang panloob na baterya.",
        "ceb": "I-unplug ang mga USB accessory. Susiha ang charger ug cable kon may makitang kadaot; ayaw gamita ang nadaot nga charger. Pindota ang power button ug Caps Lock: kon may suga nga mitubag, adunay kuryente ang laptop. Kon walay mitubag, isaksok pag-usab ang charger sa nagtrabaho nga outlet ug hupti ang power button og 20 ka segundo aron mapugos ang restart. Ayaw ablihi ang laptop o tangtanga ang sulod nga baterya.",
    },
    "Power-light colors differ by manufacturer, so the color alone cannot identify the fault. Dell uses the power button light and Caps Lock to tell whether the laptop has power; Microsoft treats blank-screen checks separately.": {
        "tl": "Iba-iba ang kulay ng ilaw ng power sa bawat tagagawa, kaya ang kulay lamang ay hindi sapat para malaman ang problema. Gamitin ng Dell ang ilaw ng power button at Caps Lock para malaman kung may kuryente; hiwalay na tinitingnan ng Microsoft ang blangkong iskrin.",
        "ceb": "Lainlain ang kolor sa suga sa power matag tiggama, busa ang kolor lang dili igo aron mahibaloan ang sayop. Gigamit sa Dell ang suga sa power button ug Caps Lock aron masayran kon adunay kuryente; bulag nga gisusi sa Microsoft ang blangko nga iskrin.",
    },
    "The power light or Caps Lock responds, and the fan or startup logo appears. If it shuts off again or stays blank, stop and contact a technician.": {
        "tl": "Tumutugon ang ilaw ng power o Caps Lock, at lumilitaw ang bentilador o logo ng startup. Kung nag-o-off ulit o nananatiling blangko, huminto at makipag-ugnayan sa technician.",
        "ceb": "Mitubag ang suga sa power o Caps Lock, ug makita ang bentilador o logo sa pagsugod. Kon nag-off na usab o nagpabiling blangko, undangi ug kontaka ang technician.",
    },
    "Check brightness and wake the laptop": {
        "tl": "Suriin ang liwanag at gisingin ang laptop",
        "ceb": "Susiha ang kahayag ug pukawa ang laptop",
    },
    "Press the brightness-up key on your keyboard several times. Then press any key or tap the touchpad to wake the laptop.": {
        "tl": "Pindutin nang ilang beses ang key para taasan ang liwanag sa keyboard. Pagkatapos, pindutin ang anumang key o i-tap ang touchpad para gisingin ang laptop.",
        "ceb": "Pindota og pipila ka beses ang key sa pagtaas sa kahayag sa keyboard. Dayon, pindota ang bisan unsang key o i-tap ang touchpad aron pukawon ang laptop.",
    },
    "Brightness can be at its lowest, or the laptop may be asleep with the screen off while the power light is still on.": {
        "tl": "Maaaring pinakamababa ang liwanag, o natutulog ang laptop na patay ang iskrin habang naka-on pa ang ilaw ng power.",
        "ceb": "Mahimong pinakaubos ang kahayag, o natulog ang laptop nga patay ang iskrin samtang naka-on pa ang suga sa power.",
    },
    "If this was the cause, the picture comes back right away.": {
        "tl": "Kung ito ang dahilan, bumabalik agad ang larawan.",
        "ceb": "Kon kini ang hinungdan, mobalik dayon ang hulagway.",
    },
    "Do you have an external monitor or TV and an HDMI cable you can use for a quick test?": {
        "tl": "May hiwalay na monitor o TV at HDMI cable ka bang magagamit para sa mabilis na pagsusuri?",
        "ceb": "Aduna ka bay bulag nga monitor o TV ug HDMI cable nga magamit alang sa dali nga pagsulay?",
    },
    "An external screen tells us whether the laptop is producing a picture at all.": {
        "tl": "Makikita sa hiwalay na iskrin kung nakakagawa ba ng larawan ang laptop.",
        "ceb": "Makita sa gawas nga iskrin kon naghimo ba ang laptop og hulagway.",
    },
    "Yes, I can test": {"tl": "Oo, masusubukan ko", "ceb": "Oo, masulayan nako"},
    "No, I can't": {"tl": "Hindi ko masusubukan", "ceb": "Dili nako masulayan"},
    "Test with an external monitor": {
        "tl": "Subukan gamit ang hiwalay na monitor",
        "ceb": "Sulayi gamit ang gawas nga monitor",
    },
    "Connect the monitor or TV to the laptop's HDMI port, turn it on, and select the matching input. Then press the Windows key + P and choose 'Duplicate'.": {
        "tl": "Ikonekta ang monitor o TV sa HDMI port ng laptop, i-on ito, at piliin ang tamang input. Pagkatapos, pindutin ang Windows key + P at piliin ang 'Duplicate'.",
        "ceb": "Ikonekta ang monitor o TV sa HDMI port sa laptop, i-on kini, ug pilia ang husto nga input. Dayon, pindota ang Windows key + P ug pilia ang 'Duplicate'.",
    },
    "If the external screen works, the laptop is producing a picture and the problem is likely its own screen.": {
        "tl": "Kung gumana ang hiwalay na iskrin, nakakagawa ng larawan ang laptop at malamang sarili nitong iskrin ang problema.",
        "ceb": "Kon nagtrabaho ang gawas nga iskrin, naghimo ang laptop og hulagway ug lagmit ang kaugalingon niyang iskrin ang problema.",
    },
    "The external screen may take a few seconds to show the desktop.": {
        "tl": "Maaaring tumagal ng ilang segundo bago lumitaw ang desktop sa hiwalay na iskrin.",
        "ceb": "Mahimong molungtad og pipila ka segundo sa dili pa mogawas ang desktop sa gawas nga iskrin.",
    },
    "The external screen shows the desktop": {
        "tl": "Lumitaw ang desktop sa hiwalay na iskrin",
        "ceb": "Nagpakita ang desktop sa gawas nga iskrin",
    },
    "The external screen is blank too": {
        "tl": "Blangko rin ang hiwalay na iskrin",
        "ceb": "Blangko usab ang gawas nga iskrin",
    },
    "Look for a faint picture": {
        "tl": "Hanapin ang malabong larawan",
        "ceb": "Pangitaa ang hapos nga hulagway",
    },
    "Dim the room lights. Shine a phone flashlight at an angle on the screen and look closely for a faint Windows login or desktop.": {
        "tl": "Dimin ang ilaw ng silid. I-angled ang flashlight ng phone sa iskrin at hanapin ang malabong login ng Windows o desktop.",
        "ceb": "Himoa nga hapos ang suga sa kwarto. I-angle ang flashlight sa phone ng iskrin ug pangitaa ang hapos nga login sa Windows o desktop.",
    },
    "If you can faintly see the picture, the laptop is working but the screen's backlight is not lighting it.": {
        "tl": "Kung malabo mong makita ang larawan, gumagana ang laptop pero hindi nililiyagan ng backlight ang iskrin.",
        "ceb": "Kon hapos nimo makita ang hulagway, nagtrabaho ang laptop apan ang backlight sa iskrin dili nagpasiugda niini.",
    },
    "You would only see a very dark outline if the backlight is the problem.": {
        "tl": "Mala-im na outline lang ang makikita mo kung ang backlight ang problema.",
        "ceb": "Mangitngit lang nga outline ang makita kon ang backlight ang problema.",
    },
    "I can faintly see something": {
        "tl": "May malabo akong nakikita",
        "ceb": "May hapos akong makita",
    },
    "I see nothing": {"tl": "Wala akong nakikita", "ceb": "Wala akong makita"},
    "Do a power reset": {"tl": "Gawin ang power reset", "ceb": "Buhata ang power reset"},
    "Hold the power button for 20 seconds to force a restart. Unplug any USB devices first. Then plug in only the charger and try again. Do not open the laptop or remove an internal battery.": {
        "tl": "Hawakan ang power button nang 20 segundo para pilitin ang restart. I-unplug muna ang anumang USB device. Isaksok muli ang charger lang at subukan ulit. Huwag buksan ang laptop o tanggalin ang panloob na baterya.",
        "ceb": "Hupti ang power button og 20 ka segundo aron mapugos ang restart. I-unplug una ang bisan unsang USB device. Isaksok pag-usab ang charger lang ug sulayi na usab. Ayaw ablihi ang laptop o tangtanga ang sulod nga baterya.",
    },
    "A forced restart clears a stuck power or display state. Microsoft lists this as a basic blank-screen step.": {
        "tl": "Ang pinilit na restart ay nag-aalis ng nakongkong power o display state. Ilan ito ng Microsoft sa mga pangunahing hakbang para sa blangkong iskrin.",
        "ceb": "Ang pinugos nga restart makalimpyo sa natigayong power o display state. Gilista kini sa Microsoft isip batakang lakang alang sa blangko nga iskrin.",
    },
    "The laptop may start more slowly than usual and the fan may spin up briefly.": {
        "tl": "Baka mas mabagal mag-start ang laptop kaysa karaniwan at sandaling umiikot ang bentilador.",
        "ceb": "Mahimong mas hinay magsugod ang laptop kaysa kadaghanan ug mubo nga umikot ang bentilador.",
    },
    "Opens YouTube in a new tab. Videos are made by other people, so follow the steps on this page. If a video asks you to open the case or change BIOS settings, stop.": {
        "tl": "Bubukas ang YouTube sa bagong tab. Ginawa ng ibang tao ang mga video, kaya sundin ang mga hakbang sa pahinang ito. Kung hinihiling ng video na buksan ang case o baguhin ang BIOS, huminto.",
        "ceb": "Mogaabli ang YouTube sa bag-ong tab. Gibuhat sa ubang tawo ang mga video, busa sunda ang mga lakang niining panid. Kon ang video mangayo og pag-abli sa case o pag-usab sa BIOS, undangi.",
    },
    "The guidance above is based on official material, in simpler words. If anything differs, follow the source. It opens in a new tab.": {
        "tl": "Ang mga tagubilin sa itaas ay batay sa opisyal na materyal, sa mas simpleng salita. Kung may pagkakaiba, sundin ang sanggunian. Bubukas ito sa bagong tab.",
        "ceb": "Ang mga panudlo sa ibabaw gibase sa opisyal nga materyal, sa mas yano nga pulong. Kon adunay kalainan, sunda ang tinubdan. Mogaabli kini sa bag-ong tab.",
    },
    "Show technical explanation": {
        "tl": "Ipakita ang teknikal na paliwanag",
        "ceb": "Ipakita ang teknikal nga pasabot",
    },
    # ---- Studio UI (home deck, compact interview, result and feedback cards) ----
    "Safe by design": {"tl": "Ligtas sa disenyo", "ceb": "Luwas sa disenyo"},
    "No electrical or hardware teardown": {
        "tl": "Walang electrical work o pagbukas ng hardware",
        "ceb": "Walay electrical work o pagbukas sa hardware",
    },
    "Pick a popular model (optional)": {
        "tl": "Pumili ng sikat na model (opsyonal)",
        "ceb": "Pilia ang sikat nga model (opsyonal)",
    },
    "JavaScript is off. Both brand sets stay visible: fill only the one for your device.": {
        "tl": "Naka-off ang JavaScript. Parehong makikita ang brand fields: punan lang ang para sa kagamitan mo.",
        "ceb": "Naka-off ang JavaScript. Parehong makita ang brand fields: pun-a lang ang para sa imong kagamitan.",
    },
    "Troubleshooting progress": {"tl": "Progreso sa pag-aayos", "ceb": "Pag-uswag sa pag-ayo"},
    "Conversation": {"tl": "Usapan", "ceb": "Panag-istoryahanay"},
    "Earlier steps": {"tl": "Mga naunang hakbang", "ceb": "Mga naaging lakang"},
    "last checked": {"tl": "huling sinuri", "ceb": "katapusang gisusi"},
    "may be out of date, double-check on the page": {
        "tl": "baka luma na, i-double-check sa page",
        "ceb": "tingali karaan na, susiha pag-usab sa panid",
    },
    "Great — it looks like that fixed it.": {
        "tl": "Ayos — mukhang naayos na ito.",
        "ceb": "Maayo — morag naayo na kini.",
    },
    "Fix something else": {"tl": "Ayusin ang iba pa", "ceb": "Ayuhon ang uban"},
    "Log in to save & fix something else": {
        "tl": "Mag-login para i-save at ayusin ang iba pa",
        "ceb": "Log in aron matipigan ug ayuhon ang uban",
    },
    "Start another problem": {"tl": "Simulan ang ibang problema", "ceb": "Sugdi ang lain nga problema"},
    "Log in to save & start another": {
        "tl": "Mag-login para i-save at simulan ang iba pa",
        "ceb": "Log in aron matipigan ug sugdi ang lain",
    },
    "Saved to your history.": {"tl": "Na-save sa iyong history.", "ceb": "Natipigan sa imong kasaysayan."},
    "Log in or create an account to save this session.": {
        "tl": "Mag-login o magparehistro para i-save ang session na ito.",
        "ceb": "Log in o magparehistro aron matipigan kini nga sesyon.",
    },
    "Thanks for your review": {"tl": "Salamat sa iyong review", "ceb": "Salamat sa imong review"},
    "Your feedback helps us improve alalAI.": {
        "tl": "Ang feedback mo ay tumutulong para mapabuti ang alalAI.",
        "ceb": "Ang imong feedback makatabang sa pagpauswag sa alalAI.",
    },
    "How did this fix go?": {"tl": "Paano ang pag-aayos?", "ceb": "Unsa ang pag-ayo?"},
    "Optional. Your feedback helps us improve alalAI and is not shown publicly.": {
        "tl": "Opsyonal. Ang feedback mo ay tumutulong para mapabuti ang alalAI at hindi ito ipinapakita sa publiko.",
        "ceb": "Opsyonal. Ang imong feedback makatabang sa pagpauswag sa alalAI ug dili kini ipakita sa publiko.",
    },
    "Star rating": {"tl": "Rating na bituin", "ceb": "Rating sa bituon"},
    "Choose a rating": {"tl": "Pumili ng rating", "ceb": "Pilia ang rating"},
    "Optional comment": {"tl": "Opsyonal na komento", "ceb": "Opsyonal nga komento"},
    "What worked well? What could be clearer?": {
        "tl": "Ano ang maayos? Ano ang dapat linawin?",
        "ceb": "Unsa ang maayo? Unsa ang kinahanglan klarohon?",
    },
    "Send feedback": {"tl": "Ipadala ang feedback", "ceb": "Ipadala ang feedback"},
    # ---- Studio 2: visible image quick-pick and always-on reply composer ----
    "Tap a picture to fill the brand and model. You can still type your own below.": {
        "tl": "I-tap ang larawan para mapunan ang brand at model. Puwede ka ring mag-type ng sarili mo sa ibaba.",
        "ceb": "I-tap ang litrato aron mapuno ang brand ug model. Mahimo ka usab mag-type sa imong kaugalingon sa ubos.",
    },
    "Tap a popular model picture to choose it": {
        "tl": "I-tap ang larawan ng sikat na model para piliin ito",
        "ceb": "I-tap ang litrato sa sikat nga model aron kini pilion",
    },
    "See all models or type your own": {
        "tl": "Tingnan lahat ng model o i-type ang sarili mo",
        "ceb": "Tan-awa ang tanan nga model o i-type ang imong kaugalingon",
    },
    "Or answer in your own words": {
        "tl": "O sagutin sa sarili mong salita",
        "ceb": "O tubag sa imong kaugalingong pulong",
    },
    "English, Tagalog or Bisaya is fine. We match your answer to the safe choices above.": {
        "tl": "Puwede ang English, Tagalog o Bisaya. Itutugma namin ang sagot mo sa ligtas na pagpipilian sa itaas.",
        "ceb": "Ok ang English, Tagalog o Bisaya. Itugma namon ang imong tubag sa luwas nga pagpili sa ibabaw.",
    },
    "Type naturally in English, Tagalog or Bisaya. We match your answer to the safe choices above.": {
        "tl": "I-type lang kung ano ang sasabihin mo sa English, Tagalog o Bisaya. Itutugma namin ang sagot mo sa ligtas na pagpipilian sa itaas.",
        "ceb": "I-type lang kung unsa ang isulti mo sa English, Tagalog o Bisaya. Itugma namon ang imong tubag sa luwas nga pagpili sa ibabaw.",
    },
    # ---- Backend reliability flashes (Phase 0) ----
    "This session can no longer continue because its saved steps are unavailable. Please start again.": {
        "tl": "Hindi na maaaring ipagpatuloy ang session na ito dahil hindi na available ang mga naka-save na hakbang. Paki-start ulit.",
        "ceb": "Dili na mahimong ipadayon kini nga sesyon tungod kay dili na magamit ang mga natipig nga lakang. Palihug sugdi pag-usab.",
    },
    "This page is out of date. Use the latest steps on the interview page.": {
        "tl": "Luma na ang page na ito. Gamitin ang pinakabagong mga hakbang sa interview page.",
        "ceb": "Karaan na kini nga panid. Gamita ang pinakabag-o nga mga lakang sa panid sa interbyu.",
    },
    "We couldn't save that answer. Please try again.": {
        "tl": "Hindi namin ma-save ang sagot. Paki-try ulit.",
        "ceb": "Dili namon matipigan ang tubag. Palihug sulayi pag-usab.",
    },
    "For your safety, we stopped the guided steps and prepared a professional referral.": {
        "tl": "Para sa iyong kaligtasan, hininto namin ang mga hakbang at naghanda ng referral sa propesyonal.",
        "ceb": "Alang sa imong kaluwasan, gihunong namon ang mga lakang ug nag-andam og referral sa propesyonal.",
    },
    "This session was already saved. You can start another problem now.": {
        "tl": "Na-save na ang session na ito. Puwede ka na magsimula ng ibang problema.",
        "ceb": "Natipigan na kini nga sesyon. Mahimo ka na magsugod sa lain nga problema.",
    },
    "We couldn't save that device right now. Please try again.": {
        "tl": "Hindi namin ma-save ang device sa ngayon. Paki-try ulit.",
        "ceb": "Dili namon matipigan ang device karon. Palihug sulayi pag-usab.",
    },
    # ---- AI outage notices (Phase 0B) ----
    "AI screenshot reading is temporarily unavailable. Type the error message below and I will still look it up.": {
        "tl": "Pansamantalang hindi available ang pagbasa ng screenshot gamit ang AI. I-type ang error message sa ibaba at hahanapin pa rin namin ito.",
        "ceb": "Temporary dili magamit ang pagbasa og screenshot gamit ang AI. I-type ang error message sa ubos ug pangitaon gihapon namon kini.",
    },
    "You have reached the screenshot limit for this visit. Type the error message below and I will still look it up.": {
        "tl": "Naabot mo na ang limitasyon ng screenshot para sa pagbisitang ito. I-type ang error message sa ibaba at hahanapin pa rin namin ito.",
        "ceb": "Naabot na nimo ang limitasyon sa screenshot para sa kini nga bisita. I-type ang error message sa ubos ug pangitaon gihapon namon kini.",
    },
    "Reading screenshots needs the AI feature, which is not available right now. Type the error message below and I will still look it up.": {
        "tl": "Ang pagbasa ng screenshot ay nangangailangan ng AI feature, na hindi available ngayon. I-type ang error message sa ibaba at hahanapin pa rin namin ito.",
        "ceb": "Ang pagbasa og screenshot nanginahanglan og AI feature, nga dili magamit karon. I-type ang error message sa ubos ug pangitaon gihapon namon kini.",
    },
}


def get_language():
    """UI language is fixed to English.

    Multilingual behavior is handled only inside AI/conversation responses via
    per-message/per-session detection (see detect_language and ts['language']).
    """
    return "en"


_ENGLISH_MARKERS = (
    "the", "is", "are", "am", "my", "your", "it", "its", "not", "no", "yes",
    "does", "do", "did", "can't", "cant", "cannot", "won't", "wont", "doesn't", "dont", "don't",
    "isn't", "isnt", "aren't", "arent", "when", "after", "before", "with", "without",
    "screen", "laptop", "computer", "turn", "on", "off", "slow", "sound", "audio",
    "internet", "wifi", "wi-fi", "error", "please", "help", "what", "how", "why",
    "and", "but", "or", "to", "from", "then", "still", "again", "very", "just",
    "stopped", "working", "won", "black", "blue", "restart", "restarting", "frozen",
    "battery", "charging", "charge", "mouse", "keyboard", "printer", "camera",
)


def detect_language(text, fallback="en"):
    """Guess the language of free text so replies follow the language the user wrote in.

    Distinctive function words are scored; ambiguous words shared by Tagalog and
    Bisaya are left out. Empty or unclear text uses fallback (default English).
    """
    fallback = fallback if fallback in LANGUAGE_LABELS else "en"
    value = (text or "").lower()
    if not value.strip():
        return fallback
    scores = {}
    for language, markers in _LANGUAGE_MARKERS.items():
        scores[language] = sum(
            2 if len(marker) > 3 else 1
            for marker in markers
            if re.search(r"(?<!\w)" + re.escape(marker) + r"(?!\w)", value)
        )
    if scores["ceb"] > scores["tl"] and scores["ceb"] > 0:
        return "ceb"
    if scores["tl"] > scores["ceb"] and scores["tl"] > 0:
        return "tl"
    en_score = sum(1 for marker in _ENGLISH_MARKERS if re.search(r"(?<!\w)" + re.escape(marker) + r"(?!\w)", value))
    if en_score > 0:
        return "en"
    # Ambiguous text: keep the current conversation language when available.
    return fallback


def translate(message):
    """Return interface text in English.

    The application UI is intentionally English-only. Conversation/AI text may be
    multilingual, but it is generated separately and must not drive UI translation.
    """
    return message


def translate_conversation(message, language=None):
    """Translate static conversation/tree text for the active conversation language.

    Used only for troubleshooting conversation content (decision-tree steps,
    options, causes). UI chrome must use translate()/tr() which stays English.
    """
    language = language if language in LANGUAGE_LABELS else "en"
    if language == "en" or not isinstance(message, str):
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
        f"Write every user-facing explanatory text field primarily in {target}. Follow the user's "
        "natural level of code-switching, and keep familiar technical terms, product names, code, "
        f"machine-readable enum values, and these explicitly preserved fields unchanged: {exempt}. "
        "Do not force awkward translations of standard technical terms. Before returning the result, "
        "check that every natural-language field is understandable in the selected language."
    )
