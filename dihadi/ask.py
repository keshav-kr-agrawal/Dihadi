"""Understand a worker's question, in Hindi, Hinglish, English, Bengali, Punjabi, Odia or Assamese, without guessing.

Anything not said stays None, and the app asks for it. Job words are matched to a skill class
from the job lists that orders themselves print (Chandigarh, Sikkim), and the answer says so.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from unicodedata import normalize

from .languages import words

STATES = {
    "Delhi": "delhi|dilli|new delhi|दिल्ली|nct",
    "Chandigarh": "chandigarh|चंडीगढ़|चंडीगढ",
    "Odisha": "odisha|orissa|bhubaneswar|cuttack|ओडिशा|उड़ीसा|भुवनेश्वर",
    "Assam": "assam|guwahati|असम|गुवाहाटी",
    "Mizoram": "mizoram|aizawl|मिजोरम|मिज़ोरम|आइजोल",
    "Nagaland": "nagaland|kohima|dimapur|नागालैंड|कोहिमा",
    "Sikkim": "sikkim|gangtok|सिक्किम|गंगटोक",
    "Andaman and Nicobar Islands": "andaman|nicobar|port blair|sri vijaya puram|अंडमान|निकोबार|पोर्ट ब्लेयर",
    "Punjab": "punjab|ludhiana|amritsar|jalandhar|mohali|पंजाब|लुधियाना|अमृतसर|जालंधर|मोहाली|पटियाला|बठिंडा",
    "Haryana": "haryana|gurgaon|gurugram|faridabad|panipat|हरियाणा|गुड़गांव|गुरुग्राम|फरीदाबाद|पानीपत|सोनीपत|मानेसर",
    "Uttar Pradesh": "uttar pradesh|up|noida|lucknow|kanpur|ghaziabad|agra|varanasi|उत्तर प्रदेश|यूपी|नोएडा|लखनऊ|कानपुर|गाजियाबाद",
    "Bihar": "bihar|patna|बिहार|पटना",
    "Rajasthan": "rajasthan|jaipur|jodhpur|kota|राजस्थान|जयपुर",
    "Madhya Pradesh": "madhya pradesh|mp|bhopal|indore|मध्य प्रदेश|भोपाल|इंदौर",
    "Maharashtra": "maharashtra|mumbai|pune|nagpur|महाराष्ट्र|मुंबई|पुणे",
    "Gujarat": "gujarat|surat|ahmedabad|vadodara|rajkot|गुजरात|सूरत|अहमदाबाद",
    "Karnataka": "karnataka|bengaluru|bangalore|mysuru|कर्नाटक|बेंगलुरु|बैंगलोर",
    "Tamil Nadu": "tamil nadu|tamilnadu|chennai|coimbatore|tiruppur|तमिलनाडु|चेन्नई",
    "Kerala": "kerala|kochi|thiruvananthapuram|केरल|कोच्चि",
    "Telangana": "telangana|hyderabad|तेलंगाना|हैदराबाद",
    "Andhra Pradesh": "andhra|vijayawada|visakhapatnam|vizag|आंध्र|विजयवाड़ा",
    "West Bengal": "कलकत्ता|calcutta|west bengal|bengal|kolkata|howrah|बंगाल|कोलकाता",
    "Jharkhand": "jharkhand|ranchi|jamshedpur|dhanbad|झारखंड|रांची",
    "Chhattisgarh": "chhattisgarh|chattisgarh|raipur|छत्तीसगढ़|रायपुर",
    "Uttarakhand": "uttarakhand|dehradun|haridwar|उत्तराखंड|देहरादून",
    "Himachal Pradesh": "himachal|shimla|हिमाचल|शिमला",
    "Jammu and Kashmir": "jammu|kashmir|srinagar|जम्मू|कश्मीर|श्रीनगर",
    "Ladakh": "ladakh|leh|लद्दाख|लेह",
    "Goa": "goa|panaji|गोवा|पणजी",
    "Tripura": "tripura|agartala|त्रिपुरा|अगरतला",
    "Manipur": "manipur|imphal|मणिपुर|इंफाल",
    "Meghalaya": "meghalaya|shillong|मेघालय|शिलांग",
    "Arunachal Pradesh": "arunachal|itanagar|अरुणाचल|ईटानगर",
    "Puducherry": "puducherry|pondicherry|पुडुचेरी",
    "Dadra and Nagar Haveli and Daman and Diu": "daman|silvassa|dadra|दमन|सिलवासा",
    "Lakshadweep": "lakshadweep|लक्षद्वीप",
}

# People name their city more often than their state.
CITIES = {
    "Delhi": "narela|bawana|okhla|नरेला|बवाना|ओखला",
    "Odisha": "rourkela|sambalpur|berhampur|राउरकेला|संबलपुर|कटक", "Assam": "dibrugarh|silchar|jorhat|डिब्रूगढ़|सिलचर",
    "Punjab": "patiala|bathinda", "Haryana": "sonipat|manesar|rohtak|hisar|karnal|ambala|bahadurgarh|rewari|रोहतक|हिसार|करनाल|अंबाला|बहादुरगढ़|रेवाड़ी|गुडगांव|फ़रीदाबाद",
    "Uttar Pradesh": "greater noida|meerut|allahabad|prayagraj|gorakhpur|bareilly|aligarh|moradabad|jhansi|mathura|ayodhya|banaras|saharanpur|firozabad|मेरठ|इलाहाबाद|प्रयागराज|गोरखपुर|बरेली|अलीगढ़|मुरादाबाद|झांसी|मथुरा|आगरा|वाराणसी|बनारस|अयोध्या|ग़ाज़ियाबाद|गाज़ियाबाद|सहारनपुर|फिरोजाबाद|फ़िरोज़ाबाद",
    "Bihar": "gaya(?= (?:me|mein|bihar|dist|zil|jil))|muzaffarpur|bhagalpur|darbhanga|purnia|begusarai|chhapra|siwan|गया जिला|मुजफ्फरपुर|मुज़फ़्फ़रपुर|भागलपुर|दरभंगा|पूर्णिया|बेगूसराय|छपरा|सीवान",
    "Rajasthan": "udaipur|ajmer|bikaner|bhilwara|alwar|bhiwadi|jaisalmer|उदयपुर|अजमेर|बीकानेर|भीलवाड़ा|अलवर|भिवाड़ी|जोधपुर|जैसलमेर",
    "Madhya Pradesh": "gwalior|jabalpur|ujjain|pithampur|rewa|satna|ग्वालियर|जबलपुर|उज्जैन|पीथमपुर|रीवा|सतना|एमपी|इन्दौर",
    "Maharashtra": "thane|nashik|navi mumbai|aurangabad|kolhapur|solapur|bhiwandi|pimpri|ठाणे|नासिक|नाशिक|नागपुर|भिवंडी|कोल्हापुर", "Gujarat": "bhavnagar|jamnagar|vapi|morbi|gandhinagar|ankleshwar|राजकोट|वडोदरा|वापी|मोरबी|भावनगर|जामनगर",
    "Karnataka": "mysore|hubli|mangalore|mangaluru|belgaum|मैसूर|हुबली|मंगलौर|बंगलौर|बेंगलूरु", "Tamil Nadu": "madurai|trichy|salem|hosur|tirupur|मदुरै|कोयंबटूर|तिरुपुर|तिरुप्पुर", "Kerala": "cochin|kozhikode|thrissur|trivandrum|ernakulam|perumbavoor|तिरुवनंतपुरम|कोझिकोड",
    "Telangana": "secunderabad|warangal|karimnagar|nizamabad|सिकंदराबाद|वारंगल|करीमनगर|निजामाबाद", "Andhra Pradesh": "guntur|tirupati|nellore|kurnool|विशाखापत्तनम|विशाखापट्टनम|विशाखापटनम|वाइज़ैग|विज़ाग|गुंटूर|तिरुपति",
    "West Bengal": "siliguri|asansol|durgapur|haldia|सिलीगुड़ी|आसनसोल|दुर्गापुर|हावड़ा", "Jharkhand": "bokaro|hazaribagh|deoghar|giridih|बोकारो|हज़ारीबाग|हजारीबाग|देवघर|गिरिडीह|जमशेदपुर|धनबाद|टाटानगर",
    "Chhattisgarh": "bhilai|bilaspur|korba|raigarh|durg|भिलाई|बिलासपुर|कोरबा|रायगढ़|दुर्ग", "Uttarakhand": "rishikesh|rudrapur|haldwani|roorkee|हरिद्वार|ऋषिकेश|रुद्रपुर|हल्द्वानी|रुड़की",
    "Himachal Pradesh": "baddi|solan|manali|बद्दी|सोलन|मनाली", "Goa": "margao|vasco|मडगांव",
}
DISTRICTS = {
    "Uttar Pradesh": "sitapur|sultanpur|rampur|shahjahanpur|etawah|basti|gonda|bahraich|azamgarh|ballia|ghazipur|jaunpur|mirzapur|sonbhadra|deoria|kushinagar|raebareli|unnao|hapur|bulandshahr|muzaffarnagar|bijnor|budaun|etah|mainpuri|hathras|lakhimpur|fatehpur|bhadohi|सीतापुर|सुल्तानपुर|रामपुर|शाहजहांपुर|इटावा|गोंडा|बहराइच|आजमगढ़|आज़मगढ़|बलिया|गाजीपुर|जौनपुर|मिर्जापुर|मिर्ज़ापुर|देवरिया|कुशीनगर|रायबरेली|उन्नाव|हापुड़|बुलंदशहर|मुजफ्फरनगर|बिजनौर|हाथरस|लखीमपुर|फतेहपुर|भदोही|झाँसी|ग्रेटर नोएडा",
    "Bihar": "motihari|bettiah|sasaram|nalanda|samastipur|madhubani|sitamarhi|katihar|araria|saharsa|hajipur|buxar|jehanabad|nawada|munger|gopalganj|kishanganj|मोतिहारी|बेतिया|सासाराम|नालंदा|समस्तीपुर|मधुबनी|सीतामढ़ी|कटिहार|अररिया|सहरसा|हाजीपुर|बक्सर|जहानाबाद|नवादा|मुंगेर|गोपालगंज|किशनगंज",
    "Rajasthan": "banswara|barmer|bharatpur|bundi|chittorgarh|churu|dausa|dungarpur|hanumangarh|jhunjhunu|nagaur|neemrana|rajsamand|sikar|sirohi|sri ganganagar|ganganagar|tonk|बांसवाड़ा|बाँसवाड़ा|बाड़मेर|भरतपुर|बूंदी|चित्तौड़गढ़|चूरू|दौसा|डूंगरपुर|हनुमानगढ़|झुंझुनू|नागौर|नीमराना|राजसमंद|सीकर|सिरोही|गंगानगर|टोंक|कोटा",
    "Madhya Pradesh": "dewas|dhar|khandwa|khargone|ratlam|mandsaur|neemuch|chhindwara|betul|vidisha|sehore|shivpuri|morena|bhind|chhatarpur|singrauli|katni|balaghat|देवास|खंडवा|खरगोन|रतलाम|मंदसौर|नीमच|छिंदवाड़ा|बैतूल|विदिशा|सीहोर|शिवपुरी|मुरैना|भिंड|छतरपुर|सिंगरौली|कटनी|बालाघाट|सागर में",
    "Jharkhand": "gumla|dumka|godda|palamu|chatra|ramgarh|simdega|chaibasa|jharia|गुमला|दुमका|गोड्डा|पलामू|चतरा|रामगढ़|सिमडेगा|चाईबासा|झरिया|जामताड़ा",
    "Chhattisgarh": "jagdalpur|ambikapur|dhamtari|kanker|mahasamund|janjgir|surguja|dantewada|जगदलपुर|अंबिकापुर|धमतरी|कांकेर|महासमुंद|जांजगीर|सरगुजा|राजनांदगांव",
    "Haryana": "bhiwani|jhajjar|jind|kaithal|kurukshetra|narnaul|palwal|panchkula|sirsa|yamunanagar|dharuhera|kundli|भिवानी|झज्जर|जींद|कैथल|कुरुक्षेत्र|पलवल|पंचकूला|सिरसा|यमुनानगर|धारूहेड़ा|कुंडली",
    "Punjab": "hoshiarpur|kapurthala|moga|sangrur|firozpur|ferozepur|pathankot|gurdaspur|barnala|khanna|rajpura|derabassi|zirakpur|होशियारपुर|कपूरथला|मोगा|संगरूर|पठानकोट|गुरदासपुर|जीरकपुर|राजपुरा",
    "Maharashtra": "nhava sheva|panvel|kalyan|dombivli|vasai|virar|palghar|raigad|ratnagiri|satara|sangli|jalgaon|dhule|akola|amravati|chandrapur|nanded|chakan|ichalkaranji|sambhajinagar|पनवेल|कल्याण|वसई|विरार|पालघर|रत्नागिरी|सतारा|सांगली|जलगांव|अकोला|अमरावती|चंद्रपुर|नांदेड़|चाकण|औरंगाबाद|सोलापुर",
    "Gujarat": "gujrat|kandla|mundra|gandhidham|bhuj|kutch|anand|bharuch|mehsana|navsari|valsad|sanand|dahej|halol|dahod|jamnagar|junagadh|कांडला|मुंद्रा|गांधीधाम|भुज|कच्छ|भरूच|मेहसाणा|नवसारी|वलसाड|सानंद|दाहोद|जूनागढ़|अंकलेश्वर",
    "Tamil Nadu": "sriperumbudur|oragadam|kanchipuram|tiruvallur|vellore|erode|karur|namakkal|dindigul|tirunelveli|thoothukudi|tuticorin|sivakasi|ooty|nilgiris|ambur|ranipet|kanyakumari|nagercoil|होसुर|होसूर|तिरुचिरापल्ली|सेलम|ईरोड|शिवकाशी|ऊटी|वेल्लोर",
    "Karnataka": "tumkur|tumakuru|hosapete|bellary|ballari|gulbarga|kalaburagi|shimoga|udupi|hassan|mandya|dharwad|bidadi|peenya|kolar|davangere|raichur|coorg|kodagu|बेल्लारी|तुमकुर|उडुपी|धारवाड़|बेलगाम",
    "Kerala": "palakkad|malappuram|kannur|kollam|alappuzha|kottayam|wayanad|idukki|munnar|कोल्लम|कन्नूर|पलक्कड़|त्रिशूर|एर्नाकुलम",
    "Andhra Pradesh": "sri city|kakinada|rajahmundry|anantapur|kadapa|ongole|eluru|chittoor|नेल्लोर|काकीनाडा|कुरनूल",
    "Telangana": "sangareddy|patancheru|khammam|nalgonda|ramagundam|medchal|संगारेड्डी|खम्मम",
    "West Bengal": "kharagpur|malda|bardhaman|burdwan|hooghly|murshidabad|darjeeling|jalpaiguri|cooch behar|bankura|purulia|खड़गपुर|मालदा|हुगली|हल्दिया|दार्जिलिंग",
    "Odisha": "jharsuguda|angul|paradip|paradeep|balasore|puri|jajpur|koraput|rayagada|झारसुगुड़ा|अंगुल|पारादीप|बालासोर|पुरी शहर",
    "Assam": "tinsukia|nagaon|tezpur|bongaigaon|kokrajhar|तिनसुकिया|तेजपुर|जोरहाट",
    "Uttarakhand": "nainital|kashipur|pithoragarh|sitarganj|pantnagar|selaqui|chamoli|नैनीताल|काशीपुर|पिथौरागढ़|सितारगंज|पंतनगर",
    "Himachal Pradesh": "kullu|kangra|dharamshala|nalagarh|paonta|chamba|कुल्लू|कांगड़ा|धर्मशाला|नालागढ़|चंबा",
    "Jammu and Kashmir": "anantnag|baramulla|kathua|udhampur|samba|कठुआ|उधमपुर|अनंतनाग|बारामूला",
    "Ladakh": "kargil|कारगिल|कारगील",
    "Goa": "mapusa|ponda|मापुसा",
    "Delhi": "mayapuri|wazirpur|najafgarh|rohini|मायापुरी|वजीरपुर|नजफगढ़",
    "Dadra and Nagar Haveli and Daman and Diu": "diu",
}
MORE_TOWNS = {
    "Uttar Pradesh": "amroha|sambhal|shamli|baghpat|pilibhit|hardoi|barabanki|faizabad|ambedkar nagar|amethi|kaushambi|chandauli|maharajganj|siddharthnagar|shravasti|farrukhabad|kannauj|auraiya|jalaun|mahoba|chitrakoot|kasganj|khurja|modinagar|dadri|loni|renukoot|अमरोहा|संभल|शामली|बागपत|पीलीभीत|हरदोई|बाराबंकी|फैजाबाद|फ़ैज़ाबाद|अमेठी|चंदौली|महाराजगंज|सिद्धार्थनगर|फर्रुखाबाद|कन्नौज|औरैया|जालौन|उरई|महोबा|चित्रकूट|कासगंज|खुर्जा|सोनभद्र|ग़ाज़ीपुर|मुज़फ़्फ़रनगर|फ़तेहपुर|बस्ती ज़िल[\u0900-\u0963]*",
    "Bihar": "bodh ?gaya|aurangabad bihar|bhojpur|arrah|supaul|madhepura|khagaria|lakhisarai|sheikhpura|jamui|banka|kaimur|bhabua|rohtas|vaishali|bihar ?sharif|raxaul|barauni|गया ज़िल[\u0900-\u0963]*|गया में मज[\u0900-\u0963]*|बोधगया|भोजपुर|आरा शहर|सुपौल|मधेपुरा|खगड़िया|लखीसराय|शेखपुरा|जमुई|बांका|कैमूर|भभुआ|रोहतास|वैशाली|बिहार शरीफ|रक्सौल|बरौनी",
    "Rajasthan": "pali rajasthan|jalore|jhalawar|baran|dholpur|karauli|sawai madhopur|kishangarh|beawar|makrana|balotra|nathdwara|behror|kotputli|जालौर|जालोर|झालावाड़|बारां|धौलपुर|करौली|सवाई माधोपुर|किशनगढ़|ब्यावर|मकराना|बालोतरा|बहरोड़|कोटपूतली|श्रीगंगानगर",
    "Madhya Pradesh": "sagar mp|damoh|panna|tikamgarh|sidhi|shahdol|anuppur|umaria|mandla|dindori|seoni|narsinghpur|hoshangabad|narmadapuram|itarsi|harda|burhanpur|barwani|jhabua|alirajpur|shajapur|rajgarh|raisen|mandideep|ashoknagar|datia|sheopur|nagda|malanpur|दमोह|पन्ना|टीकमगढ़|सीधी ज़िल[\u0900-\u0963]*|शहडोल|अनूपपुर|उमरिया|मंडला|डिंडोरी|सिवनी|नरसिंहपुर|होशंगाबाद|इटारसी|बुरहानपुर|बड़वानी|झाबुआ|शाजापुर|राजगढ़|रायसेन|मंडीदीप|अशोकनगर|दतिया|श्योपुर|नागदा|मालनपुर",
    "Jharkhand": "koderma|lohardaga|latehar|garhwa|khunti|pakur|sahibganj|jamtara|seraikela|saraikela|adityapur|ghatshila|bermo|कोडरमा|लोहरदगा|लातेहार|गढ़वा|खूंटी|पाकुड़|साहिबगंज|सरायकेला|आदित्यपुर|घाटशिला|बेरमो",
    "Chhattisgarh": "rajnandgaon|kawardha|bemetara|balod|kondagaon|bijapur chhattisgarh|sukma|narayanpur|jashpur|surajpur|baikunthpur|manendragarh|siltara|bhatapara|कवर्धा|बेमेतरा|बालोद|कोंडागांव|सुकमा|जशपुर|सूरजपुर|बैकुंठपुर|सिलतरा|भाटापारा",
    "Haryana": "fatehabad|charkhi dadri|mahendragarh|nuh|mewat|rai sonipat|kharkhoda|bawal|ballabgarh|ballabhgarh|manesar|hansi|jagadhri|फतेहाबाद|चरखी दादरी|महेंद्रगढ़|नूंह|मेवात|खरखौदा|बावल|बल्लभगढ़|हांसी|जगाधरी|अम्बाला|बहादुरगढ",
    "Punjab": "fatehgarh sahib|mandi gobindgarh|gobindgarh|muktsar|faridkot|mansa|malerkotla|ropar|rupnagar|nawanshahr|tarn taran|fazilka|abohar|batala|phagwara|lalru|kharar|फतेहगढ़ साहिब|गोबिंदगढ़|मुक्तसर|फरीदकोट|मानसा|मलेरकोटला|रोपड़|रूपनगर|नवांशहर|तरनतारन|फाजिल्का|अबोहर|बटाला|फगवाड़ा|लालड़ू|खरड़|ज़ीरकपुर|डेराबस्सी|फिरोजपुर|फ़िरोज़पुर",
    "Maharashtra": "lonavala|lonavla|khandala|ulhasnagar|ambernath|badlapur|mira road|bhayandar|andheri|dharavi|kurla|navi ?mumbai|bhosari|hinjewadi|hinjawadi|ranjangaon|baramati|ahmednagar|ahilyanagar|shirdi|latur|osmanabad|dharashiv|beed|parbhani|hingoli|jalna|buldhana|buldana|washim|yavatmal|wardha|bhandara|gondia|gadchiroli|nandurbar|malegaon|sindhudurg|boisar|tarapur|bhusawal|butibori|लोनावला|खंडाला|उल्हासनगर|अंबरनाथ|बदलापुर|अंधेरी|धारावी|कुर्ला|नवी मुंबई|भोसरी|बारामती|अहमदनगर|शिर्डी|लातूर|उस्मानाबाद|बीड ज़िल[\u0900-\u0963]*|परभणी|हिंगोली|जालना|बुलढाणा|वाशिम|यवतमाल|वर्धा|भंडारा|गोंदिया|गढ़चिरौली|नंदुरबार|मालेगांव|डोंबिवली|बोईसर|भुसावल|धुले",
    "Gujarat": "ahmdabad|amdavad|ahemdabad|ahemadabad|baroda|nadiad|kheda|godhra|panchmahal|himmatnagar|sabarkantha|palanpur|banaskantha|patan gujarat|surendranagar|wankaner|porbandar|veraval|somnath|amreli|botad|alang|jetpur|gondal|chhota udaipur|narmada district|tapi district|vyara|bardoli|silvasa road|umbergaon|sarigam|hazira|kadi gujarat|बड़ौदा|नडियाद|खेड़ा ज़िल[\u0900-\u0963]*|गोधरा|पालनपुर|सुरेंद्रनगर|वांकानेर|पोरबंदर|वेरावल|सोमनाथ|अमरेली|बोटाद|अलंग|जेतपुर|गोंडल|बारडोली|हजीरा|गांधीनगर|आणंद",
    "Tamil Nadu": "thanjavur|tanjore|tiruchirappalli|tiruchirapalli|kumbakonam|nagapattinam|tiruvarur|cuddalore|neyveli|villupuram|viluppuram|chengalpattu|tambaram|avadi|ambattur|tiruvannamalai|krishnagiri|dharmapuri|pudukkottai|sivaganga|ramanathapuram|virudhunagar|rajapalayam|theni|tenkasi|kovilpatti|pollachi|mettupalayam|perambalur|ariyalur|kallakurichi|tirupattur|karaikudi|gummidipoondi|तंजावुर|तिरुवल्लूर|कांचीपुरम|डिंडीगुल|करूर|नामक्कल|तूतीकोरिन|तिरुनेलवेली|कन्याकुमारी|नागरकोइल",
    "Karnataka": "vijayapura|bijapur|bagalkot|gadag|haveri|koppal|yadgir|bidar|chitradurga|chikkaballapur|chikmagalur|chikkamagaluru|chamarajanagar|ramanagara|belagavi|hubballi|shivamogga|whitefield|electronic city|bommasandra|doddaballapur|nelamangala|hospet|karwar|manipal|बीदर|रायचूर|शिमोगा|दावणगेरे|हासन|मांड्या|विजयपुरा",
    "Kerala": "kasaragod|kasargod|pathanamthitta|thrissur|trichur|calicut|quilon|kottakkal|aluva|angamaly|thalassery|कासरगोड|कोट्टायम|इडुक्की|वायनाड|मलप्पुरम|कोचीन|मुन्नार",
    "Andhra Pradesh": "vijaywada|vizag|srikakulam|vizianagaram|machilipatnam|bhimavaram|tadepalligudem|proddatur|adoni|hindupur|nandyal|tenali|narasaraopet|chirala|anakapalle|visakhapatanam|अनंतपुर|कडप्पा|चित्तूर|राजमुंदरी|श्रीकाकुलम|ओंगोल|तेनाली",
    "Telangana": "mahbubnagar|mahabubnagar|adilabad|siddipet|suryapet|mancherial|jagtial|kamareddy|vikarabad|zaheerabad|bhongir|miryalaguda|shamshabad|kukatpally|jeedimetla|महबूबनगर|आदिलाबाद|नलगोंडा|सिद्दीपेट|जहीराबाद|पटनचेरु",
    "West Bengal": "barasat|barrackpore|kalyani|krishnanagar|nadia district|ranaghat|serampore|chandannagar|midnapore|medinipur|contai|tamluk|birbhum|bolpur|suri birbhum|raniganj|kulti|baharampur|berhampore|jangipur|balurghat|alipurduar|kalimpong|kurseong|salt lake|bidhannagar|बर्दवान|बर्धमान|मुर्शिदाबाद|जलपाईगुड़ी|कूचबिहार|मेदिनीपुर|रानीगंज|बांकुड़ा|पुरुलिया|कल्याणी",
    "Odisha": "bhubneswar|bhubaneshwar|bbsr|bhadrak|kendrapara|jagatsinghpur|dhenkanal|keonjhar|kendujhar|mayurbhanj|baripada|sundargarh|bargarh|balangir|bolangir|kalahandi|bhawanipatna|nuapada|ganjam|gajapati district|kandhamal|phulbani|malkangiri|nabarangpur|talcher|kalinganagar|भद्रक|केंद्रपाड़ा|ढेंकनाल|क्योंझर|मयूरभंज|बारीपदा|सुंदरगढ़|बरगढ़|बलांगीर|कालाहांडी|गंजाम|कोरापुट|तालचेर|ब्रह्मपुर ओडिशा",
    "Assam": "gauhati|guahati|dhubri|goalpara|barpeta|nalbari|sivasagar|sibsagar|golaghat|karimganj|hailakandi|lakhimpur assam|dhemaji|haflong|diphu|rangia|duliajan|digboi|numaligarh|धुबरी|बरपेटा|नलबाड़ी|शिवसागर|गोलाघाट|करीमगंज|नगांव असम",
    "Uttarakhand": "almora|bageshwar|champawat|pauri|kotdwar|tehri|uttarkashi|rudraprayag|joshimath|udham singh nagar|vikasnagar|अल्मोड़ा|बागेश्वर|चंपावत|पौड़ी|कोटद्वार|टिहरी|उत्तरकाशी|रुद्रप्रयाग|जोशीमठ|ऊधमसिंह नगर|उधम सिंह नगर|सेलाकुई|देहरादून",
    "Himachal Pradesh": "mandi himachal|bilaspur himachal|hamirpur himachal|una himachal|sirmaur|nahan|kala ?amb|barotiwala|parwanoo|palampur|keylong|lahaul|kinnaur|सिरमौर|नाहन|काला ?अंब|बरोटीवाला|परवाणू|पालमपुर|पांवटा|किन्नौर",
    "Jammu and Kashmir": "pulwama|shopian|kulgam|budgam|kupwara|ganderbal|bandipora|poonch|rajouri|doda|kishtwar|ramban|reasi|gulmarg|pahalgam|पुलवामा|कुपवाड़ा|पुंछ|राजौरी|डोडा|किश्तवाड़|रामबन|रियासी|सांबा",
    "Delhi": "dwarka|karol bagh|chandni chowk|shahdara|mundka|patparganj|jhilmil|badli delhi|nangloi|uttam nagar|seelampur|mustafabad|gandhi nagar delhi|lajpat nagar|nehru place|connaught place|saket|द्वारका|करोल बाग|चांदनी चौक|शाहदरा|मुंडका|पटपड़गंज|नांगलोई|उत्तम नगर|सीलमपुर|रोहिणी",
    "Goa": "verna|calangute|bicholim|sanquelim|पोंडा|वास्को", "Tripura": "dharmanagar|udaipur tripura|kailashahar|kailasahar|ambassa|belonia|धर्मनगर",
    "Manipur": "thoubal|bishnupur|churachandpur|ukhrul|senapati|थौबल|इम्फाल", "Meghalaya": "jowai|nongstoin|byrnihat", "Mizoram": "lunglei|champhai|kolasib|लुंगलेई",
    "Nagaland": "mokokchung|tuensang|wokha|zunheboto|दीमापुर|मोकोकचुंग", "Arunachal Pradesh": "naharlagun|pasighat|tawang|bomdila|tezu|तवांग|पासीघाट", "Sikkim": "namchi|gyalshing|rangpo|singtam|नामची|रंगपो",
    "Puducherry": "pondy|karaikal|yanam|पांडिचेरी|पॉन्डिचेरी|कराईकल", "Andaman and Nicobar Islands": "havelock|car nicobar|diglipur|mayabunder|bamboo flat|डिगलीपुर",
    "Chandigarh": "manimajra|mani majra|मनीमाजरा", "Dadra and Nagar Haveli and Daman and Diu": "silvasa|vapi daman|khanvel|सिल्वासा|दादरा", "Lakshadweep": "kavaratti|agatti|minicoy|कवरत्ती", "Ladakh": "nubra|zanskar|drass|जांस्कर",
}
STATES = {s: "|".join(x for x in (w, CITIES.get(s), DISTRICTS.get(s), MORE_TOWNS.get(s)) if x) for s, w in STATES.items()}

# Work under the central government has its own rates, whatever the state.
CENTRAL = r"central gov\w*|central sphere|kendra? sarkar\w*|के[ंन्]+द्र सरकार|के[ंन्]+द्रीय|सेंट्रल गवर्नमेंट"
MAYBE_CENTRAL = (r"cpwd|c\.p\.w\.d\.?|nhai|drdo|isro|kendriya vidyalaya|सीपीडब्ल्यूडी|सी\.?पी\.?डब्ल्यू\.?डी\.?|एनएचएआई|केंद्रीय विद्यालय|railways?|airport|major port|dock|mines?|coal ?field|collier(?:y|ies)|bsf|crpf|cisf|itbp|army|military|cantonment|cantt|ntpc|bhel|ongc|fci|post office|रेलवे|एयरपोर्ट|हवाई अड्ड[\u0900-\u0963]*|बंदरगाह|खदान|कोयला खान|कोलियरी|"
                 r"बीएसएफ|सीआरपीएफ|सेना|आर्मी|छावनी|डाकघर")
STATE_OWN = "state rate|राज्य की दर|রাজ্যের দর|ਸੂਬੇ ਦਾ ਰੇਟ|ରାଜ୍ୟ ଦର|ৰাজ্যৰ দৰ"  # the answer to "state or central?"
# The annexure to the central orders puts these cities in area A.
AREA_A = ("ahmedabad|bengaluru|bangalore|delhi|dilli|mumbai|kolkata|hyderabad|kanpur|chennai|nagpur|lucknow|pune|faridabad|ghaziabad|noida|secunderabad|gurgaon|gurugram|"
          "अहमदाबाद|बेंगलुरु|बैंगलोर|दिल्ली|मुंबई|कोलकाता|हैदराबाद|कानपुर|चेन्नई|नागपुर|लखनऊ|पुणे|फरीदाबाद|गाजियाबाद|नोएडा|सिकंदराबाद|गुड़गांव|गुरुग्राम")
WORK = [("construction", r"construction|site|building|road|निर्माण|साइट|सड़क|बिल्डिंग|इमारत"), ("agriculture", r"agricultur\w*|harvest\w*|paddy|fasal|dhan ?rop\w*|farm\w*|khet\w*|खेत[\u0900-\u0963]*|खेती|कृषि")]

# Work that some orders leave out, or give a rate of its own. data/orders/places.json says which.
TRADES = [("kiln", r"brick ?kilns?|kilns?|(?:eent|int|it) ?bhat+h?[ae]?|bhat+h?[ae] (?:me|mein|par|pe|ma[jz]door|worker|labou?r)|भट्ट[\u0900-\u0963]*|भट्ठ[\u0900-\u0963]*|ইটা? ?ভাটা[\u0980-\u09FF]*|ভাটা[\u0980-\u09FF]*|ਭੱਠ[\u0A00-\u0A65]*|ଇଟା ?ଭାଟି[\u0B00-\u0B65]*"),
          ("tea", r"tea (?:garden|estate|plantation)s?|chai (?:ke )?bag[aeh]*n\w*|patti tod\w*|चाय (?:के )?बाग[\u0900-\u0963]*|पत्ती तोड़[\u0900-\u0963]*|চা ?বাগান[\u0980-\u09FF]*|চা ?পাতা[\u0980-\u09FF]*|চাহ ?বাগি?চা[\u0980-\u09FF]*|চাহ ?বাগান[\u0980-\u09FF]*|চাহ ?পাত[\u0980-\u09FF]*|বাগানে চা|ਚਾਹ (?:ਦੇ )?ਬਾਗ[\u0A00-\u0A65]*|ଚା ?ବଗିଚା"),
          ("bidi", r"bidis?|beedis?|biri|बीड़ी|बीडी|বিড়ি|বিড়ি|ਬੀੜੀ|ବିଡ଼ି|ବିଡି"),
          ("home", r"domestic (?:help|worker|work|maid)s?|house ?maids?|maid|gharelu\w*|घरेलू|गृह ?कर्मी|গৃহকর্মী|কাজের মাসি|ਘਰੇਲੂ|ଘରୋଇ"),
          ("agriculture", r"agricultur\w*|farm\w*|khet\w*|खेत[\u0900-\u0963]*|खेती|कृषि"),
          ("building", r"construction|raj ?mistri|rajmistri|masons?|निर्माण|मकान बना[\u0900-\u0963]*|मकान बन[\u0900-\u0963]*|ढलाई|makaa?n ban\w*|ঢালাই[\u0980-\u09FF]*|dhalai|shuttering|राज ?मिस्त्री|রাজ ?মিস্ত্রি[\u0980-\u09FF]*|রাজ ?মিস্তিরি[\u0980-\u09FF]*|ৰাজ ?মিস্ত্ৰী[\u0980-\u09FF]*|কনস্ট্রাকশন[\u0980-\u09FF]*|নির্মাণ[\u0980-\u09FF]*|নিৰ্মাণ[\u0980-\u09FF]*|ਰਾਜ ?ਮਿਸਤਰੀ|ରାଜ ?ମିସ୍ତ୍ରୀ|কনষ্ট্ৰাকচন[\u0980-\u09FF]*")]

# (class, words that name it outright)
CLASSES = [
    ("highly skilled", r"highly[ -]?skilled|अति[ -]?कुशल|अत्यधिक कुशल|उच्च कुशल|हाईली स्किल्ड"),
    ("semi-skilled", r"semi[ -]?skilled|अर्ध[ -]?कुशल|अर्द्ध[ -]?कुशल|सेमी[ -]?स्किल्ड|ardh[ -]?kushal"),
    ("unskilled", r"un[ -]?skilled|अकुशल|अ-कुशल|अनस्किल्ड|akushal"),
    ("non-matriculate", r"non[ -]?matric\w*|दसवीं से कम|दसवीं फेल|दसवीं पास नहीं|नॉन[ -]?मैट्रिक|(?:[5-9]th|[5-9]वीं|पाँचवीं|पांचवीं|आठवीं|नौवीं|aathvi\w*|10th|10वीं|दसवीं|dasvi\w*) (?:pass|पास)(?=.{0,3}(?:नहीं|nahi|not))|(?:[5-9]th|[5-9]वीं|पाँचवीं|पांचवीं|आठवीं|नौवीं|aathvi\w*) (?:class )?(?:pass|पास)|(?:10th|10वीं|dasvi\w*) (?:fail|फेल)"),
    ("matriculate", r"matriculate|दसवीं पास|1[0-2]th (?:class )?pass|1[0-2]वीं पास|बारहवीं पास|dasvi\w* pass|barahvi\w* pass|inter(?:mediate)? pass|इंटर पास|मैट्रिक"),
    ("graduate", r"graduate|स्नातक|ग्रेजुएट|b\.? ?a\.? (?:pass|पास)|b\.? ?(?:com|sc|tech)\.?|बी\.? ?(?:ए|कॉम|एससी|टेक)\.?(?: पास)?"),
    ("skilled", r"skilled|कुशल|स्किल्ड|\bkushal"),
]

# Job words. The class is the one both job lists give, or the lower one where they differ.
JOBS = [  # looked for from the last to the first, so that an assistant electrician is not taken for an electrician
    ("unskilled", r"গার্ড|সিকিউরিটি|গাৰ্ড|চিকিউৰিটি|ਗਾਰਡ|ਸਿਕਿਓਰਿਟੀ|ଗାର୍ଡ|ସିକ୍ୟୁରିଟି|helpp?[ae]r|helfer|hel[pf]ar|heplar|helpr|la?bar|lebar|le[vb]er|sequ?rity|securty|chaukidar|chokidar|safayi|mazdor|majdor|majdur|mazdoor|majdoor|mazdur|majdur|labour|labourer|laborer|beldar|coolie|khalasi|sweeper|safai|cleaner|chowkidar|watchman|peon|mali|gardener|loader|packer|"
                  r"guard|security guard|securityguard|office boy|ga?u?a?rd|gaurd|security gard|swee?per|sw[ei]+per|clean(?:s|ing)? (?:the )?(?:toilets?|rooms?|floors?|house|offices?)|khet (?:ka|me|mein|par|pe) ka+m|dhulai|dhone|dhota|dhoti|(?:coal|sand|brick|cement) (?:loading|unloading|carry\w*)|manrega|mgnrega|nrega|(?:mitti|matti) (?:ka|dhone ka) ka+m|pluck\w*|harvest\w*|house ?keeping|loading|unloading|packing|palledar\w*|beldari|labourers|labours|mazdoors|helpers|ofc boy|cleaning|sweeping|(?:jhadu|jharu)(?: ?pocha)?|bartan|load(?:ing)? (?:the )?trucks?|load kar\w*|bori(?:yan)? uth\w*|tea garden|chai bag[aeh]*n|patti tod\w*|"
                  r"सामान (?:चढ़|उतार|उठा)[\u0900-\u0963]*|बोरी उठा[\u0900-\u0963]*|लोड कर[\u0900-\u0963]*|बर्तन|पोछा|चाय बागान|पत्ती तोड़[\u0900-\u0963]*|majduri|majdoori|mazduri|mazdoori|"
                  r"गार्ड|गॉर्ड|सिक्योरिटी|मनरेगा|मिट्टी (?:का काम|ढो[\u0900-\u0963]*)|ढोने|ढोता|ढोती|ढुलाई|तुड़ाई|तोड़ने|तोड़ता|तोड़ती|खेत (?:का|में|पर) काम|कप[ -]?प्लेट|सिक्यूरिटी|ऑफिस बॉय|हाउसकीपिंग|लोडिंग|लोडर|पैकिंग|पल्लेदारी|बेलदारी|मज़दूर|मजदूर|मज़दूरी|मजदूरी|लेबर|बेलदार|कुली|खलासी|सफाई|सफ़ाई|झाड़ू|चौकीदार|चपरासी|माली|दिहाड़ीदार|पल्लेदार|हम्माल|ईंट ढो"),
    ("skilled", r"pl[au]m+b[ae]r|pala?mbar|plumer|elec?tri[ct]i[ao]n|elect?rishi?[ae]n|ele[ck]tri[ck][ai]?n|carpent[ao]r|karpentar|weldar|vel?dar|pent[ae]r|paintar|draiv[ae]r|dri[vb]ar|mason|raj ?mistri|rajmistri|electrician|carpenter|welder|painter|plumber|driver|turner|fitter|mechanic|bar ?bender|(?:raj|bijli|tile|plumber)? ?mist[er]*[iy]|राजमिस्त्री|राज मिस्त्री|मिस्त्री|बिजली मिस्त्री|इलेक्ट्रीशियन|बढ़ई|वेल्डर|पेंटर|प्लंबर|प्लम्बर|ड्राइवर|ड्राईवर|कारपेंटर|कारपेन्टर|फिटर|फ़िटर|मैकेनिक|मिस्तरी|बार बेंडर|सरिया बाँध[\u0900-\u0963]*|carpentr\w*|welding|plumbing|painting|tiles? lag\w*|(?:truck|tractor|car|auto|bus|gaa?di|tempo) chala\w*|वेल्डिंग|पेंटिंग|पुताई|प्लंबिंग|बिजली का काम|वायरिंग|फिटर का काम|(?:ट्रक|ट्रैक्टर|गाड़ी|ऑटो|बस) चला[\u0900-\u0963]*|टाइल लगा[\u0900-\u0963]*|(?:ट्रक|ट्रैक्टर|कार|ऑटो|बस|गाड़ी|टेम्पो) चला[\u0900-\u0963]*"),
    ("semi-skilled", "assistant electrician|assistant fitter|assistant welder|gate ?keeper|sales ?man|store ?keeper|सेल्समैन|सहायक मिस्त्री"),
    ("unskilled", "helper|हेल्पर"),  # a mason's helper is a helper
]

MONTHS = {
    1: "jan|january|जनवरी", 2: "feb|february|फरवरी|फ़रवरी", 3: "mar|march|मार्च", 4: "apr|april|अप्रैल", 5: "may|मई", 6: "june?|जून",
    7: "july?|जुलाई", 8: "aug|august|अगस्त", 9: "sept?|september|सितंबर|सितम्बर", 10: "oct|october|अक्टूबर|अक्तूबर", 11: "nov|november|नवंबर|नवम्बर", 12: "dec|december|दिसंबर|दिसम्बर",
}
_MONTHLY = r"month|monthly|सैलरी|pagar|tankh|महीन|माह|मासिक|mahin|mahina|salary|तनख्वाह|तनख़्वाह|वेतन|पगार|per month|p\.?m\b"
_DAILY = r"day|daily|roj|दिन|रोज|रोज़|दिहाड़ी|दिहाडी|दैनिक|\bdin\b|\broz|dihadi"
_MONEY = r"rs\b|rupa?y?e+s?|रु|रुप"
# Pay counted in any other way cannot be set beside an order, which prints a day or a month. So it is asked about, never converted.
OTHER = (r"(?:per|an|each|every|/) ?(?:hours?|hrs?)\b|\bhourly|\bghant[aeo]\w*|घंट|घण्ट|ঘণ্ট|ঘন্ট|ਘੰਟ|ଘଣ୍ଟା|\bweek(?:s|ly)?\b|\bhaft\w*|हफ्त|हफ़्त|सप्ताह|সপ্তাহ|হপ্তা|ਹਫ਼ਤ|ਹਫਤ|ସପ୍ତାହ|"
         r"\bfortnight\w*|पखवाड़|(?:per|a|each|every) (?:year|annum|shift|night|trip|piece|bag|brick|thousand)\b|\byearly|\bannual\w*|\blpa\b|(?:per|a|each|every|ek|har|ik) (?:trip|chakkar|order|delivery|shirt|suit|piece|kapd\w*|thela|hafta|saturday|sunday)\b|(?:एक|हर|प्रति) (?:ट्रिप|चक्कर|ऑर्डर|शर्ट|कपड़[\u0900-\u0963]*|सूट|सोमवार|मंगलवार|बुधवार|गुरुवार|शुक्रवार|शनिवार|रविवार|इतवार|संडे)|सालाना|(?:प्रति|हर|एक) (?:साल|शिफ्ट|फेरा|नग|पीस|बोरी|ईंट|हज़ार|हजार)|\bpiece ?rate|\btheke\b|ठेके (?:पर|का|के|में)|फुट के|per sq\w*|(?:हज़ार|हजार|सौ|ha[zj]a+r|sau|thousand|hundred|\d+) ?(?:ईंट|ईट|पीस|नग|बोरी|बीड़ी|(?:eent|bricks?|pieces?|bags?)\b)")
_WEAK = r"salary|pagar|tankh|सैलरी|तनख|वेतन|पगार|বেতন|মাইনে|মাহিনা|ਤਨਖ|ଦରମା|ବେତନ|দৰমহা|दिहाड़ी|दिहाडी|dihadi|ਦਿਹਾੜੀ|হাজিরা|হাজিৰা"  # just "wages", when the sentence also says how they are counted
_N_DAYS = r"(?<![\d.,])(\d{1,2})[ -]*(?:days?|din|dino|दिनों|दिन|দিন|ਦਿਨਾਂ|ਦਿਨ|ଦିନ)"
_N_HOURS = r"(?<![\d.,])(\d{1,2})[ -]*(?:hours?|hrs?|ghant\w*|घंट[\u0900-\u0963]*|घण्ट[\u0900-\u0963]*|ঘণ্টা|ঘন্টা|ਘੰਟੇ?|ଘଣ୍ଟା)"

# Amounts said in words. Speech gives figures, but people type "छह सौ", "15k" and "साढ़े पाँच सौ".
_UNITS = "एक ek one|दो do two|तीन teen three|चार char chaar four|पाँच|पांच paanch panch five|छह छः छे chhe che chah six|सात saat sat seven|आठ aath eight|नौ nau nine"
_TO_99 = """दस das ten,ग्यारह gyarah gyara eleven,बारह barah twelve,तेरह terah thirteen,चौदह chaudah chauda fourteen,पंद्रह पन्द्रह pandrah fifteen,सोलह solah sola sixteen,सत्रह satrah satra seventeen,अठारह atharah eighteen,उन्नीस unnis nineteen,
बीस bees twenty,इक्कीस,बाईस,तेईस,चौबीस,पच्चीस pachis pachchis,छब्बीस,सत्ताईस,अट्ठाईस,उनतीस,तीस tees thirty,इकतीस,बत्तीस,तैंतीस,चौंतीस,पैंतीस paintis,छत्तीस,सैंतीस,अड़तीस,उनतालीस,चालीस chalis forty,इकतालीस,बयालीस,तैंतालीस,चवालीस,पैंतालीस paintalis,छियालीस,सैंतालीस,अड़तालीस,उनचास,
पचास pachas pachaas fifty,इक्यावन,बावन,तिरपन,चौवन,पचपन pachpan,छप्पन,सत्तावन,अट्ठावन,उनसठ,साठ saath sixty,इकसठ,बासठ,तिरसठ,चौंसठ,पैंसठ painsath,छियासठ,सड़सठ,अड़सठ,उनहत्तर,सत्तर sattar seventy,इकहत्तर,बहत्तर,तिहत्तर,चौहत्तर,पचहत्तर pachhattar pachattar,छिहत्तर,सतहत्तर,अठहत्तर,उनासी,
अस्सी assi eighty,इक्यासी,बयासी,तिरासी,चौरासी,पचासी pachasi,छियासी,सत्तासी,अट्ठासी,नवासी,नब्बे nabbe ninety,इक्यानवे,बानवे,तिरानवे,चौरानवे,पंचानवे pachanve,छियानवे,सत्तानवे,अट्ठानवे,निन्यानवे"""
NUMBERS = {w: n for n, ws in enumerate([u.replace("|", " ") for u in re.sub(r"(पाँच)\|", r"\1 ", _UNITS).split("|")] + _TO_99.replace("\n", "").split(","), 1) for w in normalize("NFC", ws).split()}
_HUNDRED = "सौ|sau|soo|hundred|শো|শত|শ|ਸੌ|ଶହ"
_THOUSAND = "हज़ार|हजार|hazaar|hazar|hajar|hajaar|thousand|k|হাজার|হাজাৰ|ਹਜ਼ਾਰ|ਹਜਾਰ|ହଜାର"
_HALF = {"सवा": .25, "sava": .25, "sawa": .25, "पौने": -.25, "paune": -.25, "साढ़े": .5, "साढे": .5, "sadhe": .5, "saadhe": .5, "sadhey": .5}
_WHOLE = {"सवा": 1.25, "sava": 1.25, "sawa": 1.25, "डेढ़": 1.5, "डेढ": 1.5, "dedh": 1.5, "ढाई": 2.5, "dhai": 2.5}
_AFTER = r"\s*(?:$|[,.;:?!।/₹)\-]|(?:plus|advance|ho|kar|kat|kaat|one|se|हो|कर|काट|कट|से|प्लस|एडवांस|pehle|pahle|tha|the|aur|and|cash|हाथ|पहले|था|थे|और|नकद|rs|rupa?y?e\w*|रु|टका|টাকা|টকা|ਰੁ|ଟଙ୍କା|per|a|an|every|each|for|in|only|day|daily|month|salary|pagar|tankh|wage|ro[zj]|din|dihadi|mahin|haft|ghant|ka|ke|ki|hi|he|hai|mil|det|de|pa|tak|me|mein|प्रति|हर|रोज|दिन|दिहाड़ी|दिहाडी|सैलरी|तनख|पगार|वेतन|मही|माह|हफ|हफ़|सप्ता|घंट|का|के|की|ही|है|हैं|मिल|दे|पा|तक|में|मे|एक|[\u0980-\u0B7F]))"  # what may follow an amount that is complete

# The same lists, with the other languages' words. Letters are put in one form, since a phone may send either.
_nfc = lambda s: normalize("NFC", s)
_more = lambda known, kind: _nfc("|".join(x for x in (known, words(kind)) if x))
STATES = {s: _more(w, s) for s, w in STATES.items()}
CLASSES = [(c, _more(w, c)) for c, w in CLASSES]
SCHOOL = "non-matriculate", "matriculate", "graduate"
JOBS = [(c, _more(w, "helper" if w.startswith("helper") else f"job {c}")) for c, w in JOBS]
_skilled = dict(JOBS)["skilled"]  # the assistant of any skilled worker is semi-skilled
JOBS = [(c, w + _nfc(f"|(?:assistant|asst\\.?|असिस्टेंट|असिस्टेन्ट|सहायक|সহকারী|সহকাৰী|ਸਹਾਇਕ|ਅਸਿਸਟੈਂਟ|ସହକାରୀ)[ -](?:{_skilled})") if c == "semi-skilled" else w) for c, w in JOBS]
MONTHS = {n: _more(w, f"month {n}") for n, w in MONTHS.items()}
CENTRAL, MAYBE_CENTRAL, AREA_A = _more(CENTRAL, "central"), _more(MAYBE_CENTRAL, "maybe"), _more(AREA_A, "area a")
WORK = [(k, _more(w, k)) for k, w in WORK]
TRADES = [(k, _nfc(w) if k not in ("agriculture", "building") else "|".join((_nfc(w), words("agriculture" if k == "agriculture" else "construction")))) for k, w in TRADES]
_MONTHLY, _DAILY, _MONEY = _more(_MONTHLY, "monthly"), _more(_DAILY, "daily"), _more(_MONEY, "money")

_IN = r"\w\u0900-\u0963\u0966-\u0B7F"  # letters and signs of these scripts, but not the full stop between them
_B0, _E0 = f"(?<![{_IN}])", f"(?![{_IN}])"
OTHER, _WEAK, _N_DAYS, _N_HOURS, _HUNDRED, _THOUSAND, _AFTER = map(_nfc, (OTHER, _WEAK, _N_DAYS, _N_HOURS, _HUNDRED, _THOUSAND, _AFTER))
# Money held back is not the pay: "500 a day, 100 is cut for food".
_CUT = _nfc(r"(?:kat|kaat)(?:e|ta|te|ti|kar|ke|a|wa)?|काट(?:ते|ता|ती|कर|के|ा|े)?|कट(?:ते|ता|ती|कर|के|ा|े|ौती|वा)?|advance|एडवांस|কেটে|কাটে|কাটেন|কাটি|ਕੱਟ(?:ਦੇ|ਦਾ|ਕੇ)?|କାଟ(?:ନ୍ତି|ି|େ)?")
_CUT_EN = r"cut(?:s|ting)?|deduct(?:s|ed|ing|ion)?"
_STOP = _nfc(r"मिल|दे(?:ते|ता|ती)|लेकिन|मगर|mil|det[ae]|lekin|\bbut\b|\bget|\bpaid|পাই|ਮਿਲ|ମିଳ")
CUT_AFTER = f"^[\\d,.]*(?:(?!{_STOP})[^\\d,;।]){{0,32}}?(?:{_B0}(?:{_CUT}){_E0}|{_B0}(?:{_CUT_EN}){_E0}(?!\\s*(?:rs\\.?|₹|of|rupees)?\\s*\\d))"
CUT_BEFORE = f"{_B0}(?:{_CUT_EN}|advance)(?:\\s+(?:of|out|rs\\.?|rupees|₹))*\\s*₹?$"
SURE_CUT = _nfc(r"(?:kaa?t|काट)\s*(?:le|ले)|cut|deduct|কেটে নে|ਕੱਟ ਲ|କାଟି ନେ")  # said so plainly that a lone amount beside it is not the pay either
PART_DAY = _nfc(r"half[ -]?day|half din|part[ -]?time|a+dh?[aei]y? din|adh[aei]y? day|आधा दिन|आधे दिन|पार्ट[ -]?टाइम")
MORE_HOURS = _nfc(r"over ?time|\bot\b|extra|ओवर ?टाइम|एक्स्ट्रा")  # "and two hours of overtime" does not make the day short
DAYS_WORKED = _nfc(r"(?<!\d)(\d{1,2})[ -]*(?:days?|din|दिन)\s*(?:a|per|in a|in|every|of)?\s*(?:month|mah[ie]+n\w*|महीन[\u0900-\u0963]*)|(?:month|mah[ie]+n\w*|महीन[\u0900-\u0963]*)\s*(?:me|mein|में|के)?\s*(?:sirf|only|just|केवल|सिर्फ|सिर्फ़)?\s*(\d{1,2})[ -]*(?:days?|din|दिन)")
_HALF, _WHOLE = ({_nfc(k): v for k, v in d.items()} for d in (_HALF, _WHOLE))
_IN_MONTH = f"(?:{'|'.join(MONTHS.values())})(?:\\s+20\\d\\d)?\\s*(?:{_MONTHLY})"  # "in the month of March" says when, not how the pay is counted
_DIGITS = str.maketrans("०१२३४५६७८९০১২৩৪৫৬৭৮৯੦੧੨੩੪੫੬੭੮੯୦୧୨୩୪୫୬୭୮୯", "0123456789" * 4, "\u200c\u200d")
_B, _E = _B0, _E0
_E_ = _E

_N = r"\d+(?:\.\d+)?|" + "|".join(sorted(NUMBERS, key=len, reverse=True))
_SINCE = _B + f"(?:{_N}) ?(?:mah[ie]+n\\w*|months?|saal|sal|years?|yrs?|महीन[\u0900-\u0963]*|साल[\u0900-\u0963]*|वर्ष)\\s*(?:se|ago|pehle|experience|ka experience|से|पहले|का अनुभव){_E}"  # how long someone has worked there
_NOW = r"\b(?:ab|abhi|now|aaj|today)\b|अब|अभी|आज(?![\u0900-\u0963])"  # "earlier 400, now 450"
_WORDS = _B + f"(?:(?:({'|'.join(_HALF)})\\s+)?({_N})|({'|'.join(_WHOLE)}))\\s*({_THOUSAND}|{_HUNDRED}){_E}(?:\\s*({_N})(?:\\s*({_HUNDRED}){_E}(?:\\s*({_N}){_E})?|{_E}))?"

# "Since 2019", "joined in March 2021": when the work began, not the day asked about. "In 2019", "last year": the day asked about.
_L = "\u0900-\u0963\u0980-\u09E3\u09F0-\u09FF\u0A00-\u0A65\u0A70-\u0A7F\u0B00-\u0B65"  # letters of these scripts, without digits and full stops
_DATE = f"(?:20[12]\\d\\s*(?:(?:की|के|ki|ke|me|mein)\\s+)?(?:{'|'.join(MONTHS.values())})(?![a-z])|(?:(?:\\d{{1,2}}(?:st|nd|rd|th)?[ ./-]+)?(?:{'|'.join(MONTHS.values())}|\\d{{1,2}})[{_L}]*[ ,./'-]+)?(?<!\\d)20[12]\\d(?!\\d))"
_BEGAN = _nfc(r"join\w*|start\w*|lag[aei]\b|laga|lagi|shuru|bharti|aaya|aayi|aaye|shift\w*|जॉइन|ज्वाइन|ज्वॉइन|जॉयन|लगा|लगी|लगे|शुरू|भर्ती|आया|आई|आए|যোগ|শুরু|ঢুকে|ঢুকি|এসে|সোমাই|আৰম্ভ|আহিছ|ਲੱਗਾ|ਲੱਗਿਆ|ਲੱਗੀ|ਸ਼ੁਰੂ|ਆਇਆ|ଯୋଗ|ଆରମ୍ଭ|ଆସି")
_SINCE_AFTER = _nfc(r"se|से|থেকে|পৰা|ਤੋਂ|ਤੋ|ଠାରୁ|ରୁ")
_EARLIER = _nfc("pehle|pahle|phle|पहले|আগে|আগৰ|ਪਹਿਲਾਂ|ଆଗରୁ|ପୂର୍ବରୁ")
BEGAN = _nfc(f"{_B}(?:joined|joining|started|began|hired|appointed|recruited|employed|came|moved|shifted)(?:\\s+[^\\s\\d,.।]+){{0,4}}?\\s+{_DATE}"
             f"|{_DATE}[{_L}]*(?:\\s+[^\\s\\d,.।]+){{0,7}}?\\s+(?:{_BEGAN})")
SINCE = _nfc(f"{_B}(?:after|since) the {_DATE} lockdown|{_DATE}(?:\\s+[^\\s\\d,.।]+){{0,2}}\\s+(?:ke|के)\\s+(?:baad|bad|बाद)\\s+(?:se|से){_E}|{_B}(?:since|from)\\s+(?:the\\s+)?(?:year\\s+)?{_DATE}|{_DATE}[{_L}]*?(?:\\s+(?:ke|ka|sal|saal|year|month|mahine|{'|'.join(MONTHS.values())}|के|साल|सन|महीने|বছর|সাল|সালের|চনৰ|চন|মাস|মাসের|মাহৰ|ਸਾਲ|ਦੇ|ਮਹੀਨੇ|ମସିହା|ସାଲ))*\\s*(?:hi\\s+|ही\\s+)?(?:{_SINCE_AFTER}){_E}(?!\\s*(?:{_EARLIER}))")
_YEARS = _nfc(r"saal|sal|years?|yrs?|साल|वर्ष|বছর|বছৰ|ਸਾਲ|ବର୍ଷ")
YEARS_AGO = _nfc(f"{_B}({_N})\\s*(?:{_YEARS})\\s*(?:ago|back|{_EARLIER}|আগতে|ਪਹਿਲੇ|ତଳେ){_E}")
LAST_YEAR = _nfc(f"{_B}(?:pichh?h?le (?:saal|sal|varsh)|last year|पिछले (?:साल|वर्ष|बरस)|गत वर्ष|গত ?বছর|গত ?বছৰ|যোৱা ?বছৰ|ਪਿਛਲੇ (?:ਸਾਲ|ਵਰ੍ਹੇ)|ଗତ ?ବର୍ଷ){_E}(?!\\s*(?:{_SINCE_AFTER}){_E})")
LAST_MONTH = _nfc(f"{_B}(?:pichh?h?le mah[ie]+n\\w*|last month|previous month|पिछले मह[\u0900-\u0963]*|गत माह|গত মাসে|যোৱা মাহত|ਪਿਛਲੇ ਮਹੀਨੇ|ଗତ ମାସରେ){_E}(?!\\s*(?:{_SINCE_AFTER}){_E})(?!.*(?:{_NOW}|join|start|{_BEGAN}))")
OVER = _nfc(f"{_B}(?:था|थी|थे|थीं|tha|thi|was|were|used to|did|ਸੀ|ਸਨ){_E}|ছিল|আছিল|ଥିଲ|{_B}(?:দিত|পেতাম){_E}")  # told as something past
STILL = _nfc(f"{_B}(?:hu|hun|hoon|hai|hain|h|am|is|are|gets?|getting|now|ab|abhi|aaj|today|आज|हूँ|हूं|हु|है|हैं|अब|अभी|এখন|পাই|পাচ্ছি|দেয়|এতিয়া|পাওঁ|দিয়ে|ਹਾਂ|ਹੈ|ਹਨ|ਹੁਣ|ଏବେ|ଅଛି){_E}|ମିଳୁଛି|କରୁଛି|ଦେଉଛନ୍ତି")  # but still so

# "Not a helper, a mason": the work that is denied is not the work.
_NOT = _nfc(r"nahi|nahin|nhi|nahee|नहीं|नही|না|নই|নয়|নহয়|নহওঁ|ਨਹੀਂ|ନୁହେଁ|ନୁହେ")
NOT_AFTER = _nfc(f"{_E}(?:\\s+(?:ka kaam|worker|का काम|କାମ|কাজ|কাম|ਦਾ ਕੰਮ))?\\s+(?:{_NOT}){_E}(?!\\s*(?:mil|मिल|de\\b|de[tn]|दे|दिय|di[ya]|পা|দি|দে|ਮਿਲ|ਦਿ|ਦੇ|ମିଳ|ଦେ))")
ON_PAPER = _nfc(f"{_E}\\s+(?:likh|लिख|on paper|bol|bata|बोल|बता)"), _nfc(f"{_B}(?:par|pe?r|lekin|magar|but|पर|लेकिन|मगर){_E}.*(?:ka+m|काम|work)")
NOT_BEFORE = r"\bnot (?:an? |the )?"
# "With a mason", "under an electrician": the helper, not the tradesman.
WITH = _nfc(r"\s+(?:ke|के)\s+(?:sa+th|साथ|ni+che|neeche|नीचे|under|अंडर|अन्डर)")
WITH_BEFORE = r"(?:helping|assist(?:ing)?|under|along ?with|helper (?:to|of|for)) (?:an? |the )?"
_NOT_PLACE = f"\\bnot\\b|{_NOT}"
PLACE_NOT = _nfc(f"\\s*(?:(?:me|mein|main|mei|में|मे|ka|ke|का|के|se|से)\\s+)?(?:{_NOT}){_E}(?!\\s*(?:mil|मिल|de\\b|de[tn]|दे|दिय|di[ya]|পা|দি|দে|ਮਿਲ|ਦਿ|ਦੇ|ମିଳ|ଦେ))")
PLACE_NOT_BEFORE = r"\bnot (?:in |at |from )?"
NEAR = _nfc(r"\s*(?:ke|se|k|के|से|এর|র|থেকে|ਦੇ|ਤੋਂ|ର)?\s*(?:(?:thod[ai]|थोड़[ािी]?|kuchh?|कुछ|(?:\d+|bis|das|बीस|दस) ?(?:km|kilometers?|किमी|किलोमीटर))\s+)?(?:border|बॉर्डर|side|paas|pas|bah?a+r|nazdik|najdik|kareeb|karib|door|dur|bagal|पास|बाहर|नज़दीक|नजदीक|करीब|क़रीब|दूर|बगल|কাছে|বাইরে|ওচৰত|ਨੇੜੇ|ਕੋਲ|ਬਾਹਰ|ପାଖ[\u0B00-\u0B65]*|ବାହାର[\u0B00-\u0B65]*)")
NEAR_BEFORE = r"\b(?:near|outside|close to|away from|(?:km|kms|kilometers?) from) "
# A day told by the clock: "7 in the morning", "raat 8 baje", "9 pm". The part of the day tells 8 in the morning from 8 at night.
DAY_PARTS = tuple(map(_nfc, ("subah|subha|sube|savere|sawere|morning|सुबह|सवेरे|সকাল|ভোর|পুৱা|ৰাতিপুৱা|ਸਵੇਰੇ|ਸਵੇਰ|ସକାଳ|a\\.?m\\.?", "sha+m|evening|afternoon|dopahar|शाम|दोपहर|সন্ধ্যা|সন্ধে|বিকেল|বিকাল|দুপুর|গধূলি|আবেলি|বিয়লি|ਸ਼ਾਮ|ਦੁਪਹਿਰ|ସନ୍ଧ୍ୟା|ଅପରାହ୍ନ|p\\.?m\\.?",
                             "raat|rat|night|रात|রাত|ৰাতি|ਰਾਤੀਂ|ਰਾਤ|ରାତି|ରାତ")))
_SAID = "|".join(w.rsplit("|", 1)[0] for w in DAY_PARTS[:2]) + "|" + DAY_PARTS[2]  # without am and pm, which only follow a number
_BAJE = _nfc("(?:baje|bje|bajhe|o.?clock|बजे|टा|টা|বজা|ਵਜੇ|ଟା)")
_LENGTH = _nfc("ghant|घंट|घण्ट|hour|hrs|ঘণ্ট|ঘন্ট|ਘੰਟ|ଘଣ୍ଟ|din|दिन|day|log|लोग|saal|साल")
TIME = _nfc(f"(?:({_SAID})\\s*(?:ke |के |ko |को |at )?)?(?<![\\d.,])(\\d{{1,2}})(?![\\d,])(?:[:.]\\d\\d| thirty| fifteen)?\\s*(?!{_LENGTH})({_BAJE})?\\s*(?:in the |at |ke |के |ko |को )?({'|'.join(DAY_PARTS)})?")
DAY_24 = r"(?<!\d)([01]?\d:|0\d)\d\d\s*(?:to|se|till|-|–|से)\s*(1[3-9]|2[0-3]):?\d\d(?!\d)"  # "06:00 to 19:00", "0800 to 1600"
SAME_HOUR = r"(?<!\d)([5-9]|1[0-2])\s*(?:to|se|-|–|से)\s*\1(?!\d)"  # "8 to 8"
_TO_12 = "|".join(sorted((w for w, n in NUMBERS.items() if 1 < n <= 12), key=len, reverse=True))
CLOCK_WORDS = _nfc(f"((?:{_SAID})\\s+(?:ke |के |at )?)({_TO_12}){_E0}(?!\\s*(?:{_HUNDRED}|{_THOUSAND}|{_LENGTH}))"), _nfc(f"{_B}({_TO_12})(?=(?: thirty| fifteen)? (?:in the |at )?(?:{'|'.join(DAY_PARTS)}){_E0})")

# Years and counts said in words: "दो हज़ार अठारह से" is since 2018, "बारह घंटे" is 12 hours.
YEAR_WORDS = _nfc(f"{_B}(?:do ha[zj]a+r|दो हज़ार|दो हजार|two thousand)\\s+(?:and\\s+)?({'|'.join(w for w, n in NUMBERS.items() if 10 <= n <= 30)})(?=\\s+(?:se|से|me|mein|में|ke|के|ki|की|since|{'|'.join(MONTHS.values())}){_E})")
COUNT_WORDS = _nfc(f"{_B}({'|'.join(sorted(NUMBERS, key=len, reverse=True))})(?=[ -]*(?:days?|din|दिन|hours?|hrs?|ghant|घंट|घण्ट|baje|बजे)|\\s+(?:se|से)\\s+(?:(?:subah|sha+m|raat|dopahar|सुबह|शाम|रात|दोपहर)\\s+)?\\S+(?: \\S+)?\\s*(?:baje|बजे))")

# When several amounts are named, the words around one often say that it is not the pay asked about.
_A, _RS, _GAP = r"(?<![\d,.])(\d[\d,]*(?:\.\d+)?)", r"(?:\s*(?:rs\.?|rupa?y?e?\w*|₹|/-|रुपये|रुपए|रुपया|रु\.?|टका))?", r"[^\d,;।.?]"
_PAID = r"pagar|salary|tankh\w*|wages?|pay|dihadi|dihari|ma[jz]duri|पगार|वेतन|सैलरी|तनख[\u0900-\u0963]*|दिहाड़ी|मज़?दूरी"
_ME = (f"mujhe|muj?hko|mujhey|mereko|mere ko|hume|humko|hamko|hame|hamein|मुझे|मुझको|मेरेको|मेरे को|हमें|हमको|(?:mer[ai]|meri|hamari|मेरी|मेरा|हमारी|my|our)(?:\\s+(?:{_PAID}))?"
       r"|\bi(?:'m| am)?\s+(?:(?:only|just|actually|am|still|now)\s+)*(?:get|gets|earn|make|receive|paid|getting|given|take home)|(?:gives?|pays?|paying|giving) (?:me|us)|हाथ में|ha+th (?:me|mein|main|mai)|in ?hand|আমি|আমাকে|মোক|ਮੈਨੂੰ|ମୋତେ|ମତେ")
MINE = [_nfc(f"{_B}(?:{_ME})(?:[^\\d;।?]){{0,22}}$"),  # what stands before the asker's own amount, and what stands after it
        _nfc(f"^[\\d,.]*{_RS}(?:\\s+[^\\s\\d,;।]+){{0,2}}?\\s*(?:ha+th (?:me|mein|main|mai)|in ?hand|हाथ में|हाथ मे|mujhe|मुझे){_E}(?![^\\d;।?]{{0,22}}\\d)")]
_OTHERS = r"dost|friends?|others?|other (?:people|workers?)|do+sr\w*|dusr\w*|ba+ki|saathi|sathi|co-?workers?|colleagues?|neighbou?r|padosi|दोस्त|दूसर[\u0900-\u0963]*|बाकी|बाक़ी|साथी|पड़ोसी"
_OFFICIAL = r"minimum|sarkari|government|govt|official|legal|kanooni|न्यूनतम|सरकारी|क़ानूनी|कानूनी"
# Money given back, cut, or shared by several people. Such pay must never be called enough on the strength of the amount named.
_BOSS = "thekedar|thekedaar|contractor|supervisor|superwiser|super ?viser|malik|maalik|seth|boss|owner|agent|dalal|manager|munshi|ठेकेदार|सुपरवाइज़र|सुपरवाइजर|मालिक|सेठ|एजेंट|दलाल|मैनेजर|मुंशी"
_GIVE = "pakda\\w*|thama\\w*|lauta\\w*|पकड़ा[\u0900-\u0963]*|थमा[\u0900-\u0963]*|de(?:ta|te|ti|na|ni|ne)|देत[\u0900-\u0963]+|देन[\u0900-\u0963]+"
_TAKES = "(?:(?:le|rakh|ले|रख) )?(?:let[aei]|rakht[aei]|लेत[\u0900-\u0963]+|रखत[\u0900-\u0963]+) (?:hai|hain|h|है|हैं)|le let[aei]|le jat[aei]|rakh let[aei]|nikal let[aei]|ले जात[\u0900-\u0963]+|ले लेत[\u0900-\u0963]+|रख लेत[\u0900-\u0963]+"
_WORKED = "kaa?t|काट|कट|kaa?m|काम|ghant|घंट|\\bhour|chh?utt|छुट्ट"  # "takes 12 hours of work" is no money, and what is cut is told apart from what is handed over
BACK = _nfc(f"(?:{_BOSS}) (?:ko|को)(?:(?!{_WORKED})[^,;।?]){{0,40}}?{_B0}(?:{_GIVE})|(?:{_GIVE})(?: (?:hu|hoon|hun|hota|padta|हूँ|हूं|होता|पड़ता))? (?:{_BOSS}) (?:ko|को)|"
            f"(?:me|mein|mai|में|मे) (?:se|से)(?:(?!{_WORKED})[^;।?]){{0,34}}?{_B0}(?:{_GIVE}|{_TAKES})|\\d[\\d,]*(?:(?!{_WORKED})[^\\d,;।?]){{0,24}}?{_B0}(?:{_TAKES})|"
            r"(?<!\bi )\b(?:takes?|keeps?)\s+(?:back\s+|away\s+)?(?:rs\.?|₹)?\s*\d{2,}(?!\s*(?:hours|hrs))|dalali|दलाली|দালালি|ਦਲਾਲੀ|ଦଲାଲି|"
            r"(?:wa+p[ai]?s|va+p[ai]?s|वापस|वापिस)\s*(?:le|de|li|di|lo|kar|ma+n?g|chah|rakh|ले|दे|कर|मांग|माँग|रख)[\w\u0900-\u0963]*|laut[ao]\w*|लौटा[\u0900-\u0963]*|(?:take|give|hand|pay|ask|want)\w*\b[^.]{0,24}\bback|(?:took|gave)\b[^.]{0,24}\bback|return\w*\s+(?:to|him|it|rs\.?|₹|\d)|kick ?backs?|commission|cut money|কাটমানি|कमीशन|"
            r"(?:ফেরত|ਵਾਪਸ|ਵਾਪਿਸ|ଫେରସ୍ତ|ওভতাই|ঘূৰাই)|ফিরিয়ে|ਮੋੜ(?:ਨੇ|ਦੇ|ਨਾ)?|ଫେରାଇ|କମିଶନ|কমিশন|ਕਮਿਸ਼ਨ")
OUT_OF = _nfc(r"\b(?:hiss[ae]|parsent|percent|chai[ -]?pani|rishwat|ghoos)\b|हिस्स[ाे]|परसेंट|प्रतिशत|चाय[ -]?पानी|रिश्वत|\b(?:sau|haz[ae]+r|hajar) (?:rup\w* )?(?:roz |mahin\w* )?(?:le|rakh|nikal) (?:let|jat)[aei]|(?:wants?|demands?|charges?) (?:rs\.? ?|₹ ?)?\d|(?:mujhe|मुझे) (?:de ?dena|wapas|दे ?देना|वापस)|\b(?:us|is|jis)(?:me|mein|mei|mai| me| mein) se\b|(?:उस|इस|जिस)(?:में| में) से|out of (?:which|it|that|this)\b|\d\s*(?:rs\.?|rupees)?\s*(?:goes?|is given|is paid|has to go) (?:back )?to\b|(?:তার|তা|এর) থেকে|তার মধ্যে|তাৰে|তাৰ পৰা|ਵਿੱਚੋਂ|ਵਿਚੋਂ|ସେଥିରୁ|(?:দিতে|দিয়ে দিতে) হয়|দিব লাগে|নিয়ে (?:নেয়|যায়)|রেখে দেয়|লৈ যায়|ৰাখি থয়|(?:ਰੱਖ|ਲੈ) ਲੈਂ?ਦ[\u0A00-\u0A65]*|ਦੇਣ[\u0A00-\u0A65]* ਪੈਂਦ[\u0A00-\u0A65]*|ନେଇ ?ଯା[\u0B00-\u0B65]*|ଦେବାକୁ ପଡ଼[\u0B00-\u0B65]*")  # some of it goes elsewhere
_PAY = "salary|salery|selary|paisa|paise|pese|pagar|tankh?w?a+h?|vetan|payment|wages?|majduri|mazdoori|सैलरी|पैसा|पैसे|पगार|तनख[\u0900-\u0963]*|वेतन|पेमेंट|भुगतान|मज़दूरी|मजदूरी"
_PAY2 = "বেতন|মাইনে|মজুরি|টাকা|পয়সা|দৰমহা|মজুৰি|টকা|পইচা|ਤਨਖਾਹ|ਤਨਖ਼ਾਹ|ਪੈਸੇ|ਪੈਸਾ|ਮਜ਼ਦੂਰੀ|ଦରମା|ଟଙ୍କା|ମଜୁରି|ପଇସା"
OWED = _nfc(  # wages that have not come: a rate that is enough on paper is no comfort then
    "(?<!chhutti )(?<!chutti )(?<!kaam )(?<!khana )(?<!room )(?<!छुट्टी )(?<!काम )(?<!खाना )(?:nahi|nahin|nhi|नहीं|नही) (?:diy[ae]|diye|di|दिया|दिए|दी|mil[ai] (?:hai|abhi)|मिल[ाी] है)|(?:still |is |are |abhi )pending|(?:baa?ki|बाकी|বাকি|বাকী|ਬਾਕੀ|ବାକି)(?!\\s*(?:log|sab|kuch|kuchh|saath|sath|worker|teen|do|din|लोग|सब|कुछ|साथ|दिन|hisab|ਸਭ|সব))|"
    "atak|atk[aie]|अटक[\u0900-\u0963]*|(?:abhi|ab|अभी|अब) (?:tak|तक) (?:nahi|nahin|nhi|नहीं|नही)(?! ?(?:bad|barh|बढ))|days? late|late by|holding (?:my|our)|দেয়নি|দেয় নি|দেয় নাই|ਨਹੀਂ ਆਈ|ਨਹੀਂ ਆਇਆ|ਨਹੀਂ ਦਿੱਤ[\u0A00-\u0A65]*|h[eo]lds? back|holding back|nobody (?:has |have )?(?:ever )?paid|(?:aadh[ai]|adh[ai]|आध[ाी]) (?:de|दे|paisa|पैसा|paid|salary)[ \\w\u0900-\u0963]|daba (?:rakh|li)\\w*|दबा (?:रख|लि)[\u0900-\u0963]*|latka|लटक|পোৱা নাই|পাইনি|পাই নি|মেলেনি|ମିଳିନ|ଦରମା ବନ୍ଦ|ਨਹੀਂ ਮਿਲ[ੀਿੇ]|(?:late|लेट|ਲੇਟ|লেট|ଲେଟ) (?:hi )?(?:mil|मिल|ਮਿਲ|ਦਿੰਦ|দেয়|ଦିଅ)[\\w\u0900-\u0963\u0A00-\u0A65\u0B00-\u0B65]*|"
    "bakaya|बकाया|(?:ek|एक) (?:bhi )?(?:rupa[iy]?y?a|रुपया|paisa|पैसा) (?:bhi |भी )?(?:nahi|nahin|nhi|नहीं|नही)|(?:aadh[ai]|adh[ai]|आध[ाी]) (?:hi |ही )?(?:mil[ai]|मिल[ाी]|di|dee|दी)|(?:hisab|hisaab|हिसाब) (?:nahi|nhi|नहीं)|(?:kal|baad me|agle mah[ie]+ne|कल|अगले महीने)(?: (?:ek ?sath|एक साथ))? (?:dunga|dega|denge|दूंगा|दूँगा|देगा|देंगे)|"
    "(?:late|लेट|der se|देर से) (?:se |से )?(?:de[tn]|mil|aat|दे|मिल|आत)[\\w\u0900-\u0963]*|(?:de[tn]|milt|aat)[ae]i? (?:hai|h|hain) (?:late|der se)|"
    f"(?<!minimum )(?<!nyuntam )(?<!न्यूनतम )(?:{_PAY})(?:(?!minimum|न्यूनतम|nyuntam)[^,;।?]){{0,30}}?\\s(?:nahi|nahin|nhi|nai|नहीं|नही) (?:mil[aei]?|milt[aei]|mil rah\\w*|di[ya]\\w*|de rah\\w*|det[aei]|aa?y[aie]|मिल[ाीे]?|मिलत[ाीे]|मिल रह[ाीे]|दिय[ाे]|दी|दिए|दे रह[ाीे]|देत[ाे]|आय[ाी]|आई)|"
    f"(?:{_PAY})[^\\d,;।?]{{0,18}}?\\s(?:baa?ki|bakaya|pending|due|roki|rok[aei]?|ruk[aie]|atk[aie]|बाकी|बाक़ी|बकाया|रोक[\u0900-\u0963]*|रुक[\u0900-\u0963]+|अटक[\u0900-\u0963]+)(?!\\s*(?:log|sab|ko|ke|लोग|सब|को|के))|"
    f"(?:time|samay|टाइम|समय) (?:pe|par|p|se|पे|पर|से) (?:(?:{_PAY}) )?(?:nahi|nahin|nhi|नहीं|नही)|"
    r"(?:not|never|n't|nt)\s+(?:(?:yet|been|being|got|get|getting|received?|given|giving|come|my|any|the|us|me)\s+){0,3}(?:paid|pay|salary|wages?)(?!\s*(?:enough|well|the min|min|less|below))|(?:salary|wages?|pay|payment) (?:is |are |has |have |was |were )?(?:still |been )?(?:not (?:been |yet )?(?:paid|given|received|come)|pending|due|held|withheld|stuck|late|delayed)|without (?:paying|giving)|ran away|(?:held|holding|kept) (?:back )?(?:my|our)?[^,.;]{0,16}(?:salary|wages?|pay)|unpaid|with(?:held|holding) (?:my |our )?(?:salary|wages?|pay)|"
    f"(?:{_PAY2})[^,;।?]{{0,24}}?(?:পাইনি|পাই নি|পাচ্ছি না|দেয়নি|দেয় নি|দিচ্ছে না|দেয় না|বাকি|আটকে|মেলেনি|পোৱা নাই|দিয়া নাই|বাকী|ਨਹੀਂ ਮਿਲ|ਨਹੀਂ ਦਿੱਤ|ਨਹੀਂ ਦੇ|ਬਾਕੀ|ਰੋਕ|ମିଳିନାହିଁ|ମିଳି ନାହିଁ|ମିଳିନି|ମିଳୁନି|ଦେଇନି|ଦେଇନାହ|ଦେଇ ନାହ|ବାକି)[\u0980-\u0B7F]*")
CUTS = f"{_CUT}|cuts?|{_nfc('deduct(?:s|ed|ing|ions?)?')}|(?:kam|कम)\\s*(?:kar\\s*ke|करके|कर के)"
_HEADS = _nfc(r"log|logo\w*|jane|jan|aadmi|aadmiyo\w*|people|persons?|workers|men|women|लोग|लोगों|जने|जन|आदमी|जनों|জন|জনে|জনের|ਜਣੇ|ਜਣਿਆਂ|ଜଣ|ଜଣଙ୍କ|জনৰ")
_TWO = _nfc(r"do|dono+|teen|tin|teeno+|cha+r|charo+|pa+nch|two|three|four|five|both|दो|दोनों|तीन|तीनों|चार|चारों|पाँच|पांच|দুই|দু|তিন|চার|ਦੋ|ਦੋਵੇਂ|ਦੋਵਾਂ|ਤਿੰਨ|ਚਾਰ|ଦୁଇ|ତିନି|ଚାରି|তিনি|চাৰি|\d{1,2}")
SHARED = (f"(?:hum|ham|hume|hamen|हम|हमें|we|us|আমরা|ਅਸੀਂ|ଆମେ|আমি)\\s+(?:(?:{_TWO})\\s+(?:{_HEADS})|(?!\\d)(?:{_TWO})(?!\\s*(?:hazar|hazaar|thousand|sau|hundred|हज़ार|हजार|सौ|হাজার|শো|ਹਜ਼ਾਰ|ਸੌ|ହଜାର|ଶହ|হাজাৰ|শ)))|(?:{_TWO})\\s*(?:{_HEADS})\\s*(?:ko|ka|ke|ki|mil\\w*|को|का|के|मिल[\u0900-\u0963]*|মিলে|মিলিয়ে|ਨੂੰ|ਮਿਲ\\w*|ମିଶି|ମିଳି|মিলি|together|for|get|share)|"
          f"(?:dono+|teeno+|charo+|दोनों|तीनों|चारों|ਦੋਵਾਂ|ਤਿੰਨਾਂ)\\s*(?:{_HEADS})?\\s*(?:ko|ka|ke|ki|को|का|के|ਨੂੰ|ਦੇ|mil\\w*|मिल[\u0900-\u0963]*)|for (?:the )?(?:{_TWO}) (?:{_HEADS}|of us)|both of us|(?:{_TWO}) of us|between us|(?:me|i) and my \\w+|(?:main|mai|mei|mujhe|मैं|मुझे)\\s*(?:aur|or|और)\\s*(?:mer[aie]|मेर[ाीे])|"
          "(?:husband|pati|miya|पति)\\s*(?:and|aur|&|-)?\\s*(?:wife|patni|biwi|bivi|पत्नी|बीवी)|দুজনে|দুজনের|তিনজনে|দুয়োজন|ଦୁଇଜଣ|ଆମ ଦୁହିଙ୍କ")
SHARED = _nfc(SHARED + "|(?:ਦੋਵਾਂ|ਦੋਵੇਂ|ਤਿੰਨਾਂ)(?: ਦਾ| ਦੇ| ਨੂੰ| ਜਣੇ)?|(?:four|three|two|five|\\d) of us (?:share|split)|share it|মিলিয়ে (?:পাই|দেয়)|ମିଶି|ମିଶାଇ")
EACH = _nfc("each|per person|per head|apiece|har ek\\w*|ek ek\\w*|sab ko alag|हर एक|एक एक|प्रत्येक|हर आदमी|har aadmi|প্রত্যেকে?|ਹਰੇਕ|ପ୍ରତ୍ୟେକ|প্ৰতিজন")
NREGA = _nfc("mg-?n?-?rega|mnrega|nrega|narega|manrega|मनरेगा|नरेगा|महात्मा गांधी नरेगा|job card|जॉब कार्ड|মনরেগা|নরেগা|একশো দিনের কাজ|১০০ দিনের কাজ|100 দিনের কাজ|ਮਨਰੇਗਾ|ਨਰੇਗਾ|ମନରେଗା|ନରେଗା|মনৰেগা|নৰেগা")
KEEP = [_nfc(x) for x in (  # this one is the pay: the whole wage before anything is cut
    f"{_A}{_RS}\\s*(?:में से|me se|mein se|mai se)(?=.*(?:{_CUT}|{_CUT_EN}|\\bpf\\b|पीएफ))",
    f"\\bgross{_GAP}{{0,14}}{_A}", f"{_A}{_RS}\\s*(?:gross|before (?:pf|esi|tax|deduct\\w*|cut\\w*))",
    f"^(?!.*(?:{_OTHERS}|{_OFFICIAL}))(?:.*?)(?:pagar|salary|tankh\\w*|पगार|वेतन|सैलरी|तनख[\u0900-\u0963]*)\\s*(?:is|hai|है|:)?\\s*(?:rs\\.?|₹)?\\s*{_A}(?!.*(?:{_NOW}))")]
DROP = [_nfc(x) for x in (f"{_A}{_RS}\\s*(?:goes?|is given|is paid) (?:back )?to\\b", f"(?:bakaya|बकाया|pending|वसूल){_GAP}{{0,14}}?{_A}", f"{_A}{_RS}\\s*(?:hai |है )?(?:bakaya|baa?ki|pending|due|बकाया|बाकी|বাকি|বাকী)(?!\\s*(?:log|sab))",  # this one is not, if another is named: an old wage, one taken back, one that is only written down
    f"{_A}{_RS}(?:(?!{_WORKED}){_GAP}){{0,16}}?{_B0}(?:commission|dalali|kiraya|कमीशन|दलाली|किराया)", f"(?:commission|dalali|kiraya|rent|कमीशन|दलाली|किराया){_GAP}{{0,12}}?{_A}", f"{_A}(?:(?!{_WORKED}){_GAP}){{0,24}}?{_B0}(?:{_TAKES})",
    f"{_A}(?:(?!{_WORKED}){_GAP}){{0,16}}?(?:{_BOSS}) (?:ko|को)", f"(?:{_BOSS}) (?:ko|को) {_GAP}{{0,8}}?{_A}(?={_GAP}{{0,14}}(?:{_GIVE}))", f"{_A}{_GAP}{{0,16}}(?:mujhe|मुझे) (?:de|दे) ?(?:dena|देना)", f"\\b(?:takes?|keeps?)\\s+(?:rs\\.?|₹)?\\s*{_A}",
    f"{_A}{_GAP}{{0,28}}?{_B}(?:tha|thi|was|were|था|थी|थे|थीं|ਸੀ|ਸਨ|ছিল|আছিল|ଥିଲା){_E}",
    f"{_B}(?:pehle|pahle|phle|earlier|previously|was|used to (?:get|pay|be|earn)|पहले|আগে|ਪਹਿਲਾਂ|ଆଗରୁ){_E}(?:(?!{_NOW}){_GAP}){{0,20}}{_A}",
    f"{_A}{_RS}\\s*(?:se|से)\\s*(?:ba[dr]h?|बढ़)", f"\\bfrom\\s*(?:rs\\.?|₹)?\\s*{_A}\\s*to\\s*(?:rs\\.?|₹)?\\s*\\d",
    f"{_A}{_RS}\\s*(?:{_NOT}){_E}(?=\\s*(?:[,;।]|\\S*\\s*\\d|balki|बल्कि))", f"\\bnot\\s*(?:rs\\.?|₹)?\\s*{_A}",
    f"{_A}{_GAP}{{0,14}}(?:by mistake|mistakenly|wrong|galti|galat|गलती|ग़लती|गलत|ग़लत)", f"(?:by mistake|mistakenly|galti se|गलती से|ग़लती से){_GAP}{{0,14}}{_A}",
    f"{_A}{_GAP}{{0,14}}(?:likh|लिख|on paper|in (?:the )?register|on (?:the )?slip)", f"(?:register|रजिस्टर|on paper|paper p[ae]r?|kaga[zj]|कागज|काग़ज़|slip){_GAP}{{0,22}}{_A}",
    f"{_A}{_RS}\\s*(?:kam|कम)\\s*(?:kar\\s*ke|करके|कर के)", f"{_A}{_GAP}{{0,14}}(?:sign|dastkhat|angutha|साइन|दस्तख़?त|अंगूठ)", f"{_B}(?:{_OTHERS}){_E}{_GAP}{{0,24}}{_A}", f"{_B}(?:{_OFFICIAL}){_E}{_GAP}{{0,24}}{_A}", f"{_A}{_RS}\\s*(?:is|hai|है)\\s*(?:the\\s+)?(?:{_OFFICIAL}){_E}")]
_TIME = r"din|roz|roj|day|mah|month|दिन|रोज|मह|माह|दिहाड़ी|dihadi|ha[zj]ri|हाजिरी|हाज़िरी|aadmi|admi|band|ma[jz]d|labou?r|helper|person|आदमी|बंद|मज|लेबर|हेल्पर|जन"
_ITEM = ("kilo|kgs?|quintals?|tons?|tonnes?|bori|boriya\\w*|bora|bags?|box|boxes|dabb[aeio]\\w*|cartons?|peti|petiya\\w*|packets?|pack|pieces?|pcs|nag|shirts?|pants?|suits?|kurt[aei]|sarees?|sari|garments?|kapd[aeo]|dozens?|darjan|met(?:er|re)s?|foot|feet|sq\\w*|"
         "trolley|truck|gaa?di|lorry|sweaters?|bricks?|eent\\w*|orders?|parcels?|deliver(?:y|ies)|trips?|chakkar|pairs?|jod[aei]|किलो|क्विंटल|टन|बोरी|बोरिय[\u0900-\u0963]*|बोरा|डिब्ब[\u0900-\u0963]*|पेटी|पैकेट|पीस|नग|कार्टन|शर्ट|पैंट|कुर्त[\u0900-\u0963]*|साड़ी|कपड़[\u0900-\u0963]*|दर्जन|मीटर|फुट|फीट|ईंट|ट्रॉली|ट्रक|गाड़ी|ऑर्डर|पार्सल|डिलीवरी|चक्कर|जोड़[\u0900-\u0963]*|"
         "কেজি|কিলো|বস্তা|প্যাকেট|পিস|বাক্স|ইট|ডজন|বস্তাত|পেকেট|ਕਿਲੋ|ਬੋਰੀ|ਪੈਕਟ|ਪੀਸ|ਡੱਬਾ|ਇੱਟ|ਦਰਜਨ|କିଲୋ|ବସ୍ତା|ପ୍ୟାକେଟ|ପିସ|ବାକ୍ସ|ଇଟା")
_COIN = "(?:rs\\.?|₹|/-|rup+[aeiy]\\w*|रुपये|रुपए|रुपया|रुपे|रु\\.?|টাকা|টকা|ਰੁਪਏ|ਰੁਪਈਏ|ଟଙ୍କା)"
_PER = "(?:per|a|an|each|every|for|in|ek|har|ke|ka|me|mein|/|एक|हर|प्रति|के|का|में|প্রতি|প্ৰতি|ਪ੍ਰਤੀ|ਹਰ|ਇੱਕ|ପ୍ରତି)"
UNSURE = [_nfc(x) for x in (f"\\d\\s*{_COIN}?\\s*(?:for|per) (?:each|every|one) (?!{_TIME}|mon|wee|week|hour|shift)", f"{_B}(?:one|each|every|ek|एक|हर) (?:full |whole |pure |poore )?(?:room|kamr[ae]|house|job|wall|floor|tank|tanki|flat|point|ball|कमर[\u0900-\u0963]*|टंकी|দেওয়াল){_E}[^\\d,;।?]{{0,16}}\\d", f"{_B}(?!mah|apne|मह|अपन)(?:[a-z]+ne|[\u0900-\u0963]+ने) (?:pe|par|पर|पे) (?:rs\\.? ?|₹ ?)?\\d",
    "\\b(?:ola|uber|rapido)\\b|(?:apni|अपनी|my own) (?:hi |ही )?(?:gaa?di|gaari|auto|taxi|cab|car|rickshaw|गाड़ी|ऑटो|टैक्सी)", "^(?!.*(?:gross|ग्रॉस)).*(?:in ?hand|ha+th|हाथ).*(?:after|baad|बाद).{0,12}(?:pf|esi|पीएफ)",
    f"(?:এটা|একটা|প্রতিটা|ਇੱਕ|ଗୋଟିଏ)\\s+(?!{_TIME}|দিন|মাস|মাহ|ਦਿਨ|ਮਹੀ|ଦିନ|ମାସ)[^\\d,;।?]{{2,24}}?(?:করলে|কৰিলে|ਕਰਨ ਦੇ|କଲେ)\\s+\\d{{1,3}}\\s*{_COIN}",
    f"(?:\\d\\s*{_COIN}|{_COIN}\\s*\\d[\\d,.]*)\\s*(?:{_PER}\\s*){{0,2}}(?:\\d+\\s*)?(?:{_ITEM}){_E}",  # "2 rupaye kilo", "300 rupees for 100 boxes"
    f"\\d\\s*{_COIN}?\\s*(?:per|प्रति|প্রতি|প্ৰতি|ਪ੍ਰਤੀ|ପ୍ରତି)\\s+(?!{_TIME}|mon|wee|week|hour|ghant|head|worker|labou|shift|year|सप्त|घंट|व्यक्ति|দিন|মাস|মাহ|ਦਿਨ|ਮਹੀ|ଦିନ|ମାସ|ঘণ্ট)[^\\s\\d,;।?]{{2,}}",  # "700 per bathroom"
    f"{_B}(?:{_ITEM}){_E}[^;।?]*\\d\\s*{_COIN}\\s*(?:each|apiece){_E}",  # "40 shirts a day at 12 rupees each"
    f"{_B}(?:per|each|har|प्रति|हर|প্রতি|প্ৰতি|ਪ੍ਰਤੀ|ପ୍ରତି)\\s*(?:{_ITEM}){_E}[^\\d,;।?]{{0,12}}\\d", f"{_B}(?:{_ITEM})\\s*(?:ka|ke|ki|का|के|की)\\s*(?:rs\\.?|₹)?\\s*\\d",
    # an amount that changes from day to day, or is paid for a piece of work
    r"(?:kabhi|कभी|sometimes|some days|kisi din|किसी दिन)[^\d;।?]{0,16}\d{2,}[^\d;।?]{0,16}(?:kabhi|कभी|sometimes|some days|other days|kisi din|किसी दिन)[^\d;।?]{0,16}\d{2,}",
    f"{_B}(?:एक|ek|har|हर|प्रति|each|per)\\s+(?!{_TIME})[^\\s\\d,;।?]{{2,}}\\s+(?:के|का|पर|पे|ke|ka|pe|par)\\s+(?:rs\\.?|₹)?\\s*\\d")]

# Where someone comes from is not where they work. What stands beside a place's name tells the two apart.
HOME_AFTER = _nfc(r"\s*(?:border|बॉर्डर)" + _E_ + r"|\s*(?:(?:me|mein|main|में|मे)\s+(?:reh?ta|reh?ti|rah?ta|rah?ti|rehte|rahte|रहत[\u0900-\u0963]*)|(?:chh?od|छोड़)(?: ?(?:ke|kar|के|कर))?)" + _E_ + r"|(?:\s*(?:के|ke|,)\s*[^\s,]+)?\s*(?:(?:ka|ke|ki|se|का|के|की|से)\s+(?:hu|hun|hoon|hoo|hai|hain|aaya|aya|aaye|aye|rehne|rahne|हूँ|हूं|हु|हैं|है|आया|आये|आए|आई|रहने|रहनेवाला|निवासी)" + _E_ + r"|(?:me|mein|main|में|मे)\s+(?:mera |मेरा )?(?:ghar|gaon|घर|गाँव|गांव)" + _E_ + r"|\s*(?:ਤੋਂ|ਦਾ ਰਹਿਣ|থেকে|ৰ পৰা|র বাসিন্দা|ରୁ ଆସି))")
HOME_BEFORE = r"(?:\bfrom|office (?:is )?in|office|हेड ऑफिस|ऑफिस|live in|living in|native of|belong to|native (?:place )?is|home ?town is|home is|born in|village in|ghar|gaon|घर|गाँव|गांव)\s+$"
WORK_AFTER = _nfc(r"\s*(?:(?:me|mein|mei|main|mai|में|मे|ਵਿੱਚ|ਵਿਚ)" + _E_ + r"|(?<=তে)|(?<=ত)|(?<=ରେ))")
WORK_BEFORE = r"\b(?:in|at)\s+$"

SCRIPTS = [("as", "[ৰৱ]"), ("bn", "[\u0980-\u09FF]"), ("pa", "[\u0A00-\u0A7F]"), ("or", "[\u0B00-\u0B7F]"), ("hi", "[\u0900-\u0963]")]


@dataclass
class Ask:
    text: str
    state: str | None = None
    category: str | None = None
    job: str | None = None  # the word the class was inferred from, when it was not named
    paid: float | None = None
    period: str = "day"
    on: dt.date | None = None
    lang: str = "hi"
    zone: str | None = None
    scope: str | None = None  # the kind of work or workplace, when the order has more than one rate
    label: str | None = None  # the exact row, once chosen
    trade: str | None = None  # work that some orders do not cover, and the word it was named with
    trade_word: str | None = None
    maybe_central: str | None = None
    among: list[str] = field(default_factory=list)  # places named, when it is not clear which one the work is in
    unclear_pay: bool = False  # pay was given, but not for a day or a month
    hours: int | None = None  # a working day said to be longer than usual
    days: int | None = None  # days worked in a month, when said
    less: str | None = None  # "back" when part of the pay is handed back, "cut" when part is cut
    shared: bool = False  # one amount for several people
    owed: bool = False  # wages that have not been paid
    nrega: bool = False  # MGNREGA work, whose wage is not in these orders


LABOUR_AT = _nfc(r"(?:khet|site|factory|sadak|road|mill|bhatt?h?[ae]|भट्ठे|भट्टे|खेत|साइट|फैक्ट्री|फैक्टरी|सड़क|मिल) (?:me|mein|par|pe|में|पर) ")  # "labour in a field", not "the wage in Delhi"
WAGES = _nfc("मज़दूरी|मजदूरी|ma[jz]d(?:u|oo)ri")


def _find(words: str, t: str):
    return re.search(_B + "(?:" + words + ")" + _E, t, re.I)


def _denied(t: str) -> str:
    """The sentence without the work it denies. What an order calls "not matriculate" is a class of its own and stays."""
    for _, w in [*JOBS, *(c for c in CLASSES if c[0].endswith("skilled"))]:
        t = re.sub(f"{_B}(?:{w}){NOT_AFTER}|{NOT_BEFORE}(?:{w}){_E}", " ", t, flags=re.I)
    if re.search(ON_PAPER[1], t, re.I):  # "helper on paper, but I do an electrician's work"
        for _, w in JOBS:
            t = re.sub(f"{_B}(?:{w}){ON_PAPER[0]}", " ", t, flags=re.I)
    w = next(w for c, w in JOBS if c == "skilled")
    return re.sub(f"{_B}(?:{w}){WITH}{_E}|{_B}{WITH_BEFORE}(?:{w}){_E}", " helper ", t, flags=re.I)


def understand(text: str, today: dt.date | None = None) -> Ask:
    t = re.sub(YEAR_WORDS, lambda m: str(2000 + NUMBERS[m[1].lower()]), _nfc(text).translate(_DIGITS), flags=re.I)
    t = re.sub(COUNT_WORDS, lambda m: str(NUMBERS[m[1].lower()]), t, flags=re.I)
    t = re.sub(CLOCK_WORDS[1], lambda m: str(NUMBERS[m[1].lower()]), re.sub(CLOCK_WORDS[0], lambda m: m[1] + str(NUMBERS[m[2].lower()]), t, flags=re.I), flags=re.I)
    a = Ask(text, on=today)
    a.lang = next((k for k, r in SCRIPTS if re.search(r, t)), None) or ("hi" if _find("kya|mein|hai|milta|milte|roz|rupaye|dihadi|mujhe|kitn[aie]", t) else "en")
    a.state, a.among = _place(t)
    if _find(CENTRAL, t):
        a.state, a.among = "Central", []
        a.zone = "Area A" if _find(AREA_A, t) else None
    elif (m := _find(MAYBE_CENTRAL, t)) and not _find(STATE_OWN, t):
        a.maybe_central = m[0]
    a.scope = next((s for s, w in WORK if _find(w, t)), None)
    a.trade, a.trade_word = next(((k, m[0]) for k, w in TRADES if (m := _find(w, t))), (None, None))
    if m := re.search(r"\b(zone|area)[ -]?([a-d])\b", t, re.I):
        a.zone = f"{m[1].title()} {m[2].upper()}"
    w_ = _denied(t)
    school = None  # "matriculate" and the like are grades of office work, so any other job that is named comes first
    for cls, w in CLASSES:
        if _find(w, w_):
            a.category, school = (None, cls) if cls in SCHOOL else (cls, None)
            break
    if not a.category:
        # A named trade wins over 'majdoori', which is also just the word for wages.
        for cls, w in reversed(JOBS):
            for m in re.finditer(f"{_B}(?:{w}){_E}", w_, re.I):
                if not re.fullmatch(WAGES, m[0], re.I) or re.search(re.escape(m[0]) + r" (?:का काम|कर|kar|kr|ka kaam)", w_, re.I) or re.search(LABOUR_AT + re.escape(m[0]), w_, re.I):
                    a.category, a.job = cls, m[0].strip()
                    break
            if a.category:
                break
        a.category = a.category or school
    a.on = _when(t, today)
    a.paid, a.period, a.unclear_pay = _pay(t)
    a.less = "back" if _find(BACK, t) else "cut" if _find(CUTS, t) else "back" if re.search(OUT_OF, t, re.I) else None
    a.shared, a.nrega = bool(_find(SHARED, t)) and not _find(EACH, t), bool(_find(NREGA, t))
    a.owed = bool(_find(OWED, t))
    long = [int(m[1]) for m in re.finditer(_N_HOURS, t, re.I) if 10 <= int(m[1]) <= 20] + [h for h in [_clock(t)] if 10 <= h <= 17]
    a.hours = max(long, default=None)
    if m := re.search(DAYS_WORKED, t, re.I):
        n = int(m[1] or m[2])
        a.days = n if 1 < n < 26 else None
        if a.days and a.paid and a.period == "month":  # a month's pay for fewer days than the order counts
            a.paid, a.unclear_pay = None, True
    return a


def _clock(t: str) -> int:
    """How long the day is, when it is told by the clock: "from 7 in the morning to 8 at night"."""
    if m := re.search(DAY_24, t):
        return int(m[2]) - int(m[1].rstrip(":"))
    at = []  # every hour that is told, on a clock of 24, or without its part of the day
    for m in re.finditer(TIME, t, re.I):
        said, n = m[1] or m[4], int(m[2])
        if (said or m[3]) and 1 <= n <= 12:
            part = next((k for k, w in enumerate(DAY_PARTS) if said and re.fullmatch(w, said, re.I)), None)
            at.append((n, None if part is None else n % 12 + (0 if part == 0 else 12 if part == 1 or 5 < n < 12 else 24)))
    if len(at) < 2:
        return 12 if re.search(SAME_HOUR, t) else 0
    (a, begin), (b, end) = at[:2]
    if begin is not None and end is not None:
        return (end - begin) % 24
    gap = (b - a) % 12  # one of the two is not said to be morning or night: the likelier length
    return gap if gap > 3 else gap + 12


def town_of(text: str, towns: dict) -> tuple[str | None, str]:
    """The area of the state's order that a named town is in. A town the worker says is not theirs, or is only near, does not count."""
    t = _nfc(text).translate(_DIGITS)
    for zone, w in towns.items():
        w = f"(?:{_nfc(w)})(?:র|ের|ৰ)?"
        if m := _find(w, re.sub(f"{_B}(?:{w}){_E}(?:{PLACE_NOT}|{NEAR})|(?:{PLACE_NOT_BEFORE}|{NEAR_BEFORE})(?:{w}){_E}", " ", t, flags=re.I)):
            return zone, m[0]
    return None, ""


def _when(t: str, today: dt.date | None) -> dt.date | None:
    past = bool(re.search(OVER, t, re.I)) and not re.search(STILL, t, re.I)
    t = re.sub(BEGAN, " ", t, flags=re.I)
    if not past or re.search(r"20[12]\d", re.sub(SINCE, " ", t, flags=re.I)):  # "from 2021 to 2023" is about 2023
        t = re.sub(SINCE, " ", t, flags=re.I)
    if past and today and not re.search(r"(?<!\d)20[12]\d(?!\d)", t):
        m = re.search(YEARS_AGO, t, re.I)
        n = 1 if re.search(LAST_YEAR, t, re.I) else 0 if not m else float(m[1]) if m[1][0].isdigit() else NUMBERS[m[1].lower()]
        if n and n == int(n) and n < 15:
            return dt.date(today.year - int(n), today.month, min(today.day, 28))
    m = re.search(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)\b", t)
    if m:
        try:
            return dt.date(int(m[3]), int(m[2]), int(m[1]))
        except ValueError:
            return today
    y = re.search(r"(?<!\d)(20[12]\d)(?!\d)", t)
    if not y:
        return today.replace(day=1) - dt.timedelta(1) if today and re.search(LAST_MONTH, t, re.I) else today
    for n, w in MONTHS.items():
        if _find(w, t):
            d = re.search(r"(?<!\d)([0-3]?\d)(?:st|nd|rd|th)?\s*(?:" + w + ")", t, re.I)
            try:
                return dt.date(int(y[1]), n, int(d[1]) if d and 1 <= int(d[1]) <= 31 else 28)
            except ValueError:
                return dt.date(int(y[1]), n, 28)
    return dt.date(int(y[1]), 12, 31)


def _place(t: str) -> tuple[str | None, list[str]]:
    """The state someone works in, and the ones to choose from when several are named and nothing says which."""
    def meant(m):
        return m and not (m[0].lower() == "up" and "UP" not in t)
    for w in STATES.values() if re.search(_NOT_PLACE, t, re.I) else ():  # "not in Hyderabad, in Warangal"
        t = re.sub(f"{_B}(?:{w}){_E}{PLACE_NOT}|{PLACE_NOT_BEFORE}(?:{w}){_E}", " ", t, flags=re.I)
    for part in reversed(re.split(r"\s*[,।]\s*", t)):  # a place on its own between commas is a choice, and the last one stands
        alone = [s for s, w in STATES.items() if re.fullmatch("(?:" + w + ")", part.strip(), re.I)]
        if alone and part.strip() != "up":
            return alone[0], []
    hits = sorted((m.start(), -len(m[0]), s, m) for s, w in STATES.items() if meant(m := _find(w, t)))
    hits = [h for i, h in enumerate(hits) if not any(g[0] <= h[0] < g[3].end() for g in hits[:i])]  # "west bengal" is one place
    home = [h for h in hits if re.match(HOME_AFTER, t[h[3].end():], re.I) or re.search(HOME_BEFORE, t[:h[0]], re.I)]
    left = [h for h in hits if h not in home]
    if len(left) > 1 and (now := re.search(_NOW, t, re.I)):  # "I was in Gurgaon, now I am in Jaipur"
        left = [h for h in left if h[0] > now.start()] or left
    if len(left) > 1:
        left = [h for h in left if re.compile(WORK_AFTER, re.I).match(t, h[3].end()) or re.search(WORK_BEFORE, t[:h[0]], re.I)] or left
    if len(left) == 1:
        return left[0][2], []
    return None, [h[2] for h in left if len(left) > 1]


def _value(m) -> float:
    n = lambda w: 0 if not w else float(w) if w[0].isdigit() else NUMBERS[w.lower()]  # noqa: E731
    half, first, whole, big, second, hundred, last = m.groups()
    size = 100 if re.fullmatch(_HUNDRED, big, re.I) else 1000
    v = (_WHOLE[whole.lower()] if whole else n(first) + _HALF.get((half or "").lower(), 0)) * size
    return v + n(second) * (100 if hundred else 1) + n(last)


def _pay(t: str) -> tuple[float | None, str, bool]:
    """What was paid, whether for a day or a month, and whether the amount was given in a way that must be asked about."""
    s = re.sub(DAY_24, " ", re.sub(_SINCE, " ", t, flags=re.I))
    s = re.sub(_IN_MONTH, " ", re.sub(r"\b\d{1,2}[./-]\d{1,2}[./-]20\d\d\b", " ", s), flags=re.I)
    part, s = False, re.sub(DAYS_WORKED, lambda m: " " * len(m[0]) if int(m[1] or m[2]) < 26 else m[0], s, flags=re.I)

    def figure(m):
        nonlocal part
        part |= not re.match(_AFTER, m.string[m.end():], re.I)
        return f"{_value(m):.10g}"
    s = re.sub(_WORDS, figure, s, flags=re.I)
    s = re.sub(_N_HOURS, lambda m: " " * len(m[0]) if int(m[1]) >= 6 else m[0], s, flags=re.I)  # the length of a day's work
    if any(re.search(x, s, re.I) for x in UNSURE):
        return None, "day", True
    short = re.search(PART_DAY, s, re.I) or not re.search(MORE_HOURS, s, re.I) and any(int(m[1]) < 6 for m in re.finditer(_N_HOURS, s, re.I))
    seen = lambda w: [m for m in re.finditer(w, s, re.I) if not (m[0][0].isascii() and m[0][0].isalpha() and s[:m.start()][-1:].isascii() and s[:m.start()][-1:].isalpha())]  # noqa: E731
    counted = [(m.start(), m.end(), "day" if int(m[1]) == 1 else "month" if 26 <= int(m[1]) <= 31 else "other") for m in re.finditer(_N_DAYS, s, re.I)]
    units = [*counted, *((m.start(), m.end(), "other") for m in seen(OTHER))]
    units += [(m.start(), m.end(), k) for w, k in ((_DAILY, "day"), (_MONTHLY, "month")) for m in seen(w) if not any(x <= m.start() < y for x, y, _ in counted)]
    weak = [u for u in units if re.match(_WEAK, s[u[0]:], re.I)]
    units = [u for u in units if u not in weak]
    kinds, weaker = {u[2] for u in units}, {u[2] for u in weak}
    usual = "month" if "month" in kinds | weaker and "day" not in kinds | weaker else "day"
    nums = [(m.start(), m.end(), float(m[0].replace(",", ""))) for m in re.finditer(r"(?<!\d)(?<!\d\.)\d[\d,]*(?:\.\d+)?", s) if not any(x <= m.start() < y for x, y, _ in counted)]
    def wage(nums):
        money = [n for n in nums if re.search(r"(₹|rs\.?|रु\.?|रुपए?|inr|ਰੁ\.?|ਰੁਪਏ|টাকা|টকা|ଟଙ୍କା)\s*$", s[max(0, n[0] - 8):n[0]], re.I) or re.match(r"[\d,.]*\s*(/-|₹|" + _MONEY + ")", s[n[0]:], re.I)]
        return money or [n for n in nums if 80 <= n[2] <= 60000 and not 2010 <= n[2] <= 2035]
    first = next((n for x in KEEP if (m := re.search(x, s, re.I)) for n in nums if n[0] == m.start(1) and n[2] >= 80), None)
    if first:
        nums = [first]
    for x in DROP:
        for m in re.finditer(x, s, re.I):
            if len(wage([n for n in nums if n[0] != m.start(1)])):
                nums = [n for n in nums if n[0] != m.start(1)]
    pick, kept = wage(nums), [n for n in nums if not re.search(CUT_AFTER, s[n[0]:], re.I) and not re.search(CUT_BEFORE, s[:n[0]], re.I)] if not first else nums
    if len(kept) < len(nums) and (wage(kept) or re.search(SURE_CUT, s, re.I)):
        pick = wage(kept)
        if not pick:
            return None, usual, True
    if pick and short:  # the printed rate is for a full day
        return None, usual, True
    if not pick:  # an amount in words that were not understood is asked for again
        return None, usual, bool(re.search(f"{_B}(?:{_HUNDRED}|{_THOUSAND}|lakh|लाख){_E}", s, re.I)) or "other" in kinds and bool(nums or _find(_MONEY, s))
    now = re.search(_NOW, s, re.I) if len(pick) > 1 else None
    if len(pick) > 1 and not (now and now.start() < pick[-1][0]):
        pick = [n for n in pick if re.search(MINE[0], s[:n[0]], re.I) or re.search(MINE[1], s[n[0]:], re.I)][-1:] or pick
        if any(n[2] != pick[0][2] and .4 < n[2] / pick[0][2] < 2.5 for n in pick):
            return None, usual, True  # two amounts that could both be the pay: the asker says which
        timed = [n for n in pick if any(u[2] != "other" and 0 <= u[0] - n[1] <= 9 or u[2] != "other" and 0 <= n[0] - u[1] <= 3 for u in units)]
        if len({n[2] for n in timed}) == 1 and pick[0] not in timed:  # "took 20,000 in advance, now 500 a day"
            pick = timed
    p, q, v = next((n for n in pick if now and n[0] > now.start()), pick[0])
    away = lambda u: u[0] - q if u[0] >= q else p - u[1]  # noqa: E731
    near = min(units, key=away, default=None)
    if part or near and near[2] == "other":
        return None, usual, True
    kind = near[2] if near else usual if weak else "month" if v >= 4000 else "day"
    if kind == "day" and v >= 4000:  # no order prints this for a day
        if near and away(near) <= 12 and "month" not in kinds | weaker:
            return None, usual, True
        kind = "month"
    if v <= 150 and not (near and away(near) <= 12):  # too little for a day, and not said to be for one: the price of a bag or a shirt
        return None, usual, True
    if kind == "month" and v < 1500:
        return None, "month", True
    return v, kind, False
