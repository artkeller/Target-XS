// Target-XS - time zone database IANA 2026f for the boards: made by tools/mktz.py, not edited by hand
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tz.h"

const char* const TZ_IANA = "2026f";
const int64_t TZ_SINCE = 1798243200;     // 2026-12-26, UTC
const int TZ_ZONES_N = 598;

const char* const TZ_RULES[] = {
    "<+00>0",
    "<+00>0<+02>-2,M3.5.0/1,M10.5.0/3",
    "<+01>-1",
    "<+02>-2",
    "<+0330>-3:30",
    "<+03>-3",
    "<+0430>-4:30",
    "<+04>-4",
    "<+0530>-5:30",
    "<+0545>-5:45",
    "<+05>-5",
    "<+0630>-6:30",
    "<+06>-6",
    "<+07>-7",
    "<+0845>-8:45",
    "<+08>-8",
    "<+09>-9",
    "<+1030>-10:30<+11>-11,M10.1.0,M4.1.0",
    "<+10>-10",
    "<+11>-11",
    "<+11>-11<+12>,M10.1.0,M4.1.0/3",
    "<+1245>-12:45<+1345>,M9.5.0/2:45,M4.1.0/3:45",
    "<+12>-12",
    "<+13>-13",
    "<+14>-14",
    "<-00>0",
    "<-01>1",
    "<-01>1<+00>,M3.5.0/0,M10.5.0/1",
    "<-02>2",
    "<-02>2<-01>,M3.5.0/-1,M10.5.0/0",
    "<-03>3",
    "<-03>3<-02>,M3.2.0,M11.1.0",
    "<-04>4",
    "<-04>4<-03>,M9.1.6/24,M4.1.6/24",
    "<-05>5",
    "<-06>6",
    "<-06>6<-05>,M9.1.6/22,M4.1.6/22",
    "<-07>7",
    "<-08>8",
    "<-0930>9:30",
    "<-09>9",
    "<-10>10",
    "<-11>11",
    "<-12>12",
    "ACST-9:30",
    "ACST-9:30ACDT,M10.1.0,M4.1.0/3",
    "AEST-10",
    "AEST-10AEDT,M10.1.0,M4.1.0/3",
    "AKST9AKDT,M3.2.0,M11.1.0",
    "AST4",
    "AST4ADT,M3.2.0,M11.1.0",
    "AWST-8",
    "CAT-2",
    "CET-1",
    "CET-1CEST,M3.5.0,M10.5.0/3",
    "CST-8",
    "CST5CDT,M3.2.0/0,M11.1.0/1",
    "CST6",
    "CST6CDT,M3.2.0,M11.1.0",
    "ChST-10",
    "EAT-3",
    "EET-2",
    "EET-2EEST,M3.4.4/50,M10.4.4/50",
    "EET-2EEST,M3.5.0/0,M10.5.0/0",
    "EET-2EEST,M3.5.0/3,M10.5.0/4",
    "EET-2EEST,M4.5.5/0,M10.5.4/24",
    "EST5",
    "EST5EDT,M3.2.0,M11.1.0",
    "GMT0",
    "GMT0BST,M3.5.0/1,M10.5.0",
    "HKT-8",
    "HST10",
    "HST10HDT,M3.2.0,M11.1.0",
    "IST-1GMT0,M10.5.0,M3.5.0/1",
    "IST-2IDT,M3.4.4/26,M10.5.0",
    "IST-5:30",
    "JST-9",
    "KST-9",
    "MSK-3",
    "MST7",
    "MST7MDT,M3.2.0,M11.1.0",
    "NST3:30NDT,M3.2.0,M11.1.0",
    "NZST-12NZDT,M9.5.0,M4.1.0/3",
    "PKT-5",
    "PST-8",
    "PST8PDT,M3.2.0,M11.1.0",
    "SAST-2",
    "SST11",
    "UTC0",
    "WAT-1",
    "WET0WEST,M3.5.0/1,M10.5.0",
    "WIB-7",
    "WIT-9",
    "WITA-8",
};

// the zone names in order, each ended by a zero byte; TZ_RULE_OF has the rule of each
const char TZ_NAMES[] =
    "Africa/Abidjan\0"
    "Africa/Accra\0"
    "Africa/Addis_Ababa\0"
    "Africa/Algiers\0"
    "Africa/Asmara\0"
    "Africa/Asmera\0"
    "Africa/Bamako\0"
    "Africa/Bangui\0"
    "Africa/Banjul\0"
    "Africa/Bissau\0"
    "Africa/Blantyre\0"
    "Africa/Brazzaville\0"
    "Africa/Bujumbura\0"
    "Africa/Cairo\0"
    "Africa/Casablanca\0"
    "Africa/Ceuta\0"
    "Africa/Conakry\0"
    "Africa/Dakar\0"
    "Africa/Dar_es_Salaam\0"
    "Africa/Djibouti\0"
    "Africa/Douala\0"
    "Africa/El_Aaiun\0"
    "Africa/Freetown\0"
    "Africa/Gaborone\0"
    "Africa/Harare\0"
    "Africa/Johannesburg\0"
    "Africa/Juba\0"
    "Africa/Kampala\0"
    "Africa/Khartoum\0"
    "Africa/Kigali\0"
    "Africa/Kinshasa\0"
    "Africa/Lagos\0"
    "Africa/Libreville\0"
    "Africa/Lome\0"
    "Africa/Luanda\0"
    "Africa/Lubumbashi\0"
    "Africa/Lusaka\0"
    "Africa/Malabo\0"
    "Africa/Maputo\0"
    "Africa/Maseru\0"
    "Africa/Mbabane\0"
    "Africa/Mogadishu\0"
    "Africa/Monrovia\0"
    "Africa/Nairobi\0"
    "Africa/Ndjamena\0"
    "Africa/Niamey\0"
    "Africa/Nouakchott\0"
    "Africa/Ouagadougou\0"
    "Africa/Porto-Novo\0"
    "Africa/Sao_Tome\0"
    "Africa/Timbuktu\0"
    "Africa/Tripoli\0"
    "Africa/Tunis\0"
    "Africa/Windhoek\0"
    "America/Adak\0"
    "America/Anchorage\0"
    "America/Anguilla\0"
    "America/Antigua\0"
    "America/Araguaina\0"
    "America/Argentina/Buenos_Aires\0"
    "America/Argentina/Catamarca\0"
    "America/Argentina/ComodRivadavia\0"
    "America/Argentina/Cordoba\0"
    "America/Argentina/Jujuy\0"
    "America/Argentina/La_Rioja\0"
    "America/Argentina/Mendoza\0"
    "America/Argentina/Rio_Gallegos\0"
    "America/Argentina/Salta\0"
    "America/Argentina/San_Juan\0"
    "America/Argentina/San_Luis\0"
    "America/Argentina/Tucuman\0"
    "America/Argentina/Ushuaia\0"
    "America/Aruba\0"
    "America/Asuncion\0"
    "America/Atikokan\0"
    "America/Atka\0"
    "America/Bahia\0"
    "America/Bahia_Banderas\0"
    "America/Barbados\0"
    "America/Belem\0"
    "America/Belize\0"
    "America/Blanc-Sablon\0"
    "America/Boa_Vista\0"
    "America/Bogota\0"
    "America/Boise\0"
    "America/Buenos_Aires\0"
    "America/Cambridge_Bay\0"
    "America/Campo_Grande\0"
    "America/Cancun\0"
    "America/Caracas\0"
    "America/Catamarca\0"
    "America/Cayenne\0"
    "America/Cayman\0"
    "America/Chicago\0"
    "America/Chihuahua\0"
    "America/Ciudad_Juarez\0"
    "America/Coral_Harbour\0"
    "America/Cordoba\0"
    "America/Costa_Rica\0"
    "America/Coyhaique\0"
    "America/Creston\0"
    "America/Cuiaba\0"
    "America/Curacao\0"
    "America/Danmarkshavn\0"
    "America/Dawson\0"
    "America/Dawson_Creek\0"
    "America/Denver\0"
    "America/Detroit\0"
    "America/Dominica\0"
    "America/Edmonton\0"
    "America/Eirunepe\0"
    "America/El_Salvador\0"
    "America/Ensenada\0"
    "America/Fort_Nelson\0"
    "America/Fort_Wayne\0"
    "America/Fortaleza\0"
    "America/Glace_Bay\0"
    "America/Godthab\0"
    "America/Goose_Bay\0"
    "America/Grand_Turk\0"
    "America/Grenada\0"
    "America/Guadeloupe\0"
    "America/Guatemala\0"
    "America/Guayaquil\0"
    "America/Guyana\0"
    "America/Halifax\0"
    "America/Havana\0"
    "America/Hermosillo\0"
    "America/Indiana/Indianapolis\0"
    "America/Indiana/Knox\0"
    "America/Indiana/Marengo\0"
    "America/Indiana/Petersburg\0"
    "America/Indiana/Tell_City\0"
    "America/Indiana/Vevay\0"
    "America/Indiana/Vincennes\0"
    "America/Indiana/Winamac\0"
    "America/Indianapolis\0"
    "America/Inuvik\0"
    "America/Iqaluit\0"
    "America/Jamaica\0"
    "America/Jujuy\0"
    "America/Juneau\0"
    "America/Kentucky/Louisville\0"
    "America/Kentucky/Monticello\0"
    "America/Knox_IN\0"
    "America/Kralendijk\0"
    "America/La_Paz\0"
    "America/Lima\0"
    "America/Los_Angeles\0"
    "America/Louisville\0"
    "America/Lower_Princes\0"
    "America/Maceio\0"
    "America/Managua\0"
    "America/Manaus\0"
    "America/Marigot\0"
    "America/Martinique\0"
    "America/Matamoros\0"
    "America/Mazatlan\0"
    "America/Mendoza\0"
    "America/Menominee\0"
    "America/Merida\0"
    "America/Metlakatla\0"
    "America/Mexico_City\0"
    "America/Miquelon\0"
    "America/Moncton\0"
    "America/Monterrey\0"
    "America/Montevideo\0"
    "America/Montreal\0"
    "America/Montserrat\0"
    "America/Nassau\0"
    "America/New_York\0"
    "America/Nipigon\0"
    "America/Nome\0"
    "America/Noronha\0"
    "America/North_Dakota/Beulah\0"
    "America/North_Dakota/Center\0"
    "America/North_Dakota/New_Salem\0"
    "America/Nuuk\0"
    "America/Ojinaga\0"
    "America/Panama\0"
    "America/Pangnirtung\0"
    "America/Paramaribo\0"
    "America/Phoenix\0"
    "America/Port-au-Prince\0"
    "America/Port_of_Spain\0"
    "America/Porto_Acre\0"
    "America/Porto_Velho\0"
    "America/Puerto_Rico\0"
    "America/Punta_Arenas\0"
    "America/Rainy_River\0"
    "America/Rankin_Inlet\0"
    "America/Recife\0"
    "America/Regina\0"
    "America/Resolute\0"
    "America/Rio_Branco\0"
    "America/Rosario\0"
    "America/Santa_Isabel\0"
    "America/Santarem\0"
    "America/Santiago\0"
    "America/Santo_Domingo\0"
    "America/Sao_Paulo\0"
    "America/Scoresbysund\0"
    "America/Shiprock\0"
    "America/Sitka\0"
    "America/St_Barthelemy\0"
    "America/St_Johns\0"
    "America/St_Kitts\0"
    "America/St_Lucia\0"
    "America/St_Thomas\0"
    "America/St_Vincent\0"
    "America/Swift_Current\0"
    "America/Tegucigalpa\0"
    "America/Thule\0"
    "America/Thunder_Bay\0"
    "America/Tijuana\0"
    "America/Toronto\0"
    "America/Tortola\0"
    "America/Vancouver\0"
    "America/Virgin\0"
    "America/Whitehorse\0"
    "America/Winnipeg\0"
    "America/Yakutat\0"
    "America/Yellowknife\0"
    "Antarctica/Casey\0"
    "Antarctica/Davis\0"
    "Antarctica/DumontDUrville\0"
    "Antarctica/Macquarie\0"
    "Antarctica/Mawson\0"
    "Antarctica/McMurdo\0"
    "Antarctica/Palmer\0"
    "Antarctica/Rothera\0"
    "Antarctica/South_Pole\0"
    "Antarctica/Syowa\0"
    "Antarctica/Troll\0"
    "Antarctica/Vostok\0"
    "Arctic/Longyearbyen\0"
    "Asia/Aden\0"
    "Asia/Almaty\0"
    "Asia/Amman\0"
    "Asia/Anadyr\0"
    "Asia/Aqtau\0"
    "Asia/Aqtobe\0"
    "Asia/Ashgabat\0"
    "Asia/Ashkhabad\0"
    "Asia/Atyrau\0"
    "Asia/Baghdad\0"
    "Asia/Bahrain\0"
    "Asia/Baku\0"
    "Asia/Bangkok\0"
    "Asia/Barnaul\0"
    "Asia/Beirut\0"
    "Asia/Bishkek\0"
    "Asia/Brunei\0"
    "Asia/Calcutta\0"
    "Asia/Chita\0"
    "Asia/Choibalsan\0"
    "Asia/Chongqing\0"
    "Asia/Chungking\0"
    "Asia/Colombo\0"
    "Asia/Dacca\0"
    "Asia/Damascus\0"
    "Asia/Dhaka\0"
    "Asia/Dili\0"
    "Asia/Dubai\0"
    "Asia/Dushanbe\0"
    "Asia/Famagusta\0"
    "Asia/Gaza\0"
    "Asia/Harbin\0"
    "Asia/Hebron\0"
    "Asia/Ho_Chi_Minh\0"
    "Asia/Hong_Kong\0"
    "Asia/Hovd\0"
    "Asia/Irkutsk\0"
    "Asia/Istanbul\0"
    "Asia/Jakarta\0"
    "Asia/Jayapura\0"
    "Asia/Jerusalem\0"
    "Asia/Kabul\0"
    "Asia/Kamchatka\0"
    "Asia/Karachi\0"
    "Asia/Kashgar\0"
    "Asia/Kathmandu\0"
    "Asia/Katmandu\0"
    "Asia/Khandyga\0"
    "Asia/Kolkata\0"
    "Asia/Krasnoyarsk\0"
    "Asia/Kuala_Lumpur\0"
    "Asia/Kuching\0"
    "Asia/Kuwait\0"
    "Asia/Macao\0"
    "Asia/Macau\0"
    "Asia/Magadan\0"
    "Asia/Makassar\0"
    "Asia/Manila\0"
    "Asia/Muscat\0"
    "Asia/Nicosia\0"
    "Asia/Novokuznetsk\0"
    "Asia/Novosibirsk\0"
    "Asia/Omsk\0"
    "Asia/Oral\0"
    "Asia/Phnom_Penh\0"
    "Asia/Pontianak\0"
    "Asia/Pyongyang\0"
    "Asia/Qatar\0"
    "Asia/Qostanay\0"
    "Asia/Qyzylorda\0"
    "Asia/Rangoon\0"
    "Asia/Riyadh\0"
    "Asia/Saigon\0"
    "Asia/Sakhalin\0"
    "Asia/Samarkand\0"
    "Asia/Seoul\0"
    "Asia/Shanghai\0"
    "Asia/Singapore\0"
    "Asia/Srednekolymsk\0"
    "Asia/Taipei\0"
    "Asia/Tashkent\0"
    "Asia/Tbilisi\0"
    "Asia/Tehran\0"
    "Asia/Tel_Aviv\0"
    "Asia/Thimbu\0"
    "Asia/Thimphu\0"
    "Asia/Tokyo\0"
    "Asia/Tomsk\0"
    "Asia/Ujung_Pandang\0"
    "Asia/Ulaanbaatar\0"
    "Asia/Ulan_Bator\0"
    "Asia/Urumqi\0"
    "Asia/Ust-Nera\0"
    "Asia/Vientiane\0"
    "Asia/Vladivostok\0"
    "Asia/Yakutsk\0"
    "Asia/Yangon\0"
    "Asia/Yekaterinburg\0"
    "Asia/Yerevan\0"
    "Atlantic/Azores\0"
    "Atlantic/Bermuda\0"
    "Atlantic/Canary\0"
    "Atlantic/Cape_Verde\0"
    "Atlantic/Faeroe\0"
    "Atlantic/Faroe\0"
    "Atlantic/Jan_Mayen\0"
    "Atlantic/Madeira\0"
    "Atlantic/Reykjavik\0"
    "Atlantic/South_Georgia\0"
    "Atlantic/St_Helena\0"
    "Atlantic/Stanley\0"
    "Australia/ACT\0"
    "Australia/Adelaide\0"
    "Australia/Brisbane\0"
    "Australia/Broken_Hill\0"
    "Australia/Canberra\0"
    "Australia/Currie\0"
    "Australia/Darwin\0"
    "Australia/Eucla\0"
    "Australia/Hobart\0"
    "Australia/LHI\0"
    "Australia/Lindeman\0"
    "Australia/Lord_Howe\0"
    "Australia/Melbourne\0"
    "Australia/NSW\0"
    "Australia/North\0"
    "Australia/Perth\0"
    "Australia/Queensland\0"
    "Australia/South\0"
    "Australia/Sydney\0"
    "Australia/Tasmania\0"
    "Australia/Victoria\0"
    "Australia/West\0"
    "Australia/Yancowinna\0"
    "Brazil/Acre\0"
    "Brazil/DeNoronha\0"
    "Brazil/East\0"
    "Brazil/West\0"
    "CET\0"
    "CST6CDT\0"
    "Canada/Atlantic\0"
    "Canada/Central\0"
    "Canada/Eastern\0"
    "Canada/Mountain\0"
    "Canada/Newfoundland\0"
    "Canada/Pacific\0"
    "Canada/Saskatchewan\0"
    "Canada/Yukon\0"
    "Chile/Continental\0"
    "Chile/EasterIsland\0"
    "Cuba\0"
    "EET\0"
    "EST\0"
    "EST5EDT\0"
    "Egypt\0"
    "Eire\0"
    "Etc/GMT\0"
    "Etc/GMT+0\0"
    "Etc/GMT+1\0"
    "Etc/GMT+10\0"
    "Etc/GMT+11\0"
    "Etc/GMT+12\0"
    "Etc/GMT+2\0"
    "Etc/GMT+3\0"
    "Etc/GMT+4\0"
    "Etc/GMT+5\0"
    "Etc/GMT+6\0"
    "Etc/GMT+7\0"
    "Etc/GMT+8\0"
    "Etc/GMT+9\0"
    "Etc/GMT-0\0"
    "Etc/GMT-1\0"
    "Etc/GMT-10\0"
    "Etc/GMT-11\0"
    "Etc/GMT-12\0"
    "Etc/GMT-13\0"
    "Etc/GMT-14\0"
    "Etc/GMT-2\0"
    "Etc/GMT-3\0"
    "Etc/GMT-4\0"
    "Etc/GMT-5\0"
    "Etc/GMT-6\0"
    "Etc/GMT-7\0"
    "Etc/GMT-8\0"
    "Etc/GMT-9\0"
    "Etc/GMT0\0"
    "Etc/Greenwich\0"
    "Etc/UCT\0"
    "Etc/UTC\0"
    "Etc/Universal\0"
    "Etc/Zulu\0"
    "Europe/Amsterdam\0"
    "Europe/Andorra\0"
    "Europe/Astrakhan\0"
    "Europe/Athens\0"
    "Europe/Belfast\0"
    "Europe/Belgrade\0"
    "Europe/Berlin\0"
    "Europe/Bratislava\0"
    "Europe/Brussels\0"
    "Europe/Bucharest\0"
    "Europe/Budapest\0"
    "Europe/Busingen\0"
    "Europe/Chisinau\0"
    "Europe/Copenhagen\0"
    "Europe/Dublin\0"
    "Europe/Gibraltar\0"
    "Europe/Guernsey\0"
    "Europe/Helsinki\0"
    "Europe/Isle_of_Man\0"
    "Europe/Istanbul\0"
    "Europe/Jersey\0"
    "Europe/Kaliningrad\0"
    "Europe/Kiev\0"
    "Europe/Kirov\0"
    "Europe/Kyiv\0"
    "Europe/Lisbon\0"
    "Europe/Ljubljana\0"
    "Europe/London\0"
    "Europe/Luxembourg\0"
    "Europe/Madrid\0"
    "Europe/Malta\0"
    "Europe/Mariehamn\0"
    "Europe/Minsk\0"
    "Europe/Monaco\0"
    "Europe/Moscow\0"
    "Europe/Nicosia\0"
    "Europe/Oslo\0"
    "Europe/Paris\0"
    "Europe/Podgorica\0"
    "Europe/Prague\0"
    "Europe/Riga\0"
    "Europe/Rome\0"
    "Europe/Samara\0"
    "Europe/San_Marino\0"
    "Europe/Sarajevo\0"
    "Europe/Saratov\0"
    "Europe/Simferopol\0"
    "Europe/Skopje\0"
    "Europe/Sofia\0"
    "Europe/Stockholm\0"
    "Europe/Tallinn\0"
    "Europe/Tirane\0"
    "Europe/Tiraspol\0"
    "Europe/Ulyanovsk\0"
    "Europe/Uzhgorod\0"
    "Europe/Vaduz\0"
    "Europe/Vatican\0"
    "Europe/Vienna\0"
    "Europe/Vilnius\0"
    "Europe/Volgograd\0"
    "Europe/Warsaw\0"
    "Europe/Zagreb\0"
    "Europe/Zaporozhye\0"
    "Europe/Zurich\0"
    "Factory\0"
    "GB\0"
    "GB-Eire\0"
    "GMT\0"
    "GMT+0\0"
    "GMT-0\0"
    "GMT0\0"
    "Greenwich\0"
    "HST\0"
    "Hongkong\0"
    "Iceland\0"
    "Indian/Antananarivo\0"
    "Indian/Chagos\0"
    "Indian/Christmas\0"
    "Indian/Cocos\0"
    "Indian/Comoro\0"
    "Indian/Kerguelen\0"
    "Indian/Mahe\0"
    "Indian/Maldives\0"
    "Indian/Mauritius\0"
    "Indian/Mayotte\0"
    "Indian/Reunion\0"
    "Iran\0"
    "Israel\0"
    "Jamaica\0"
    "Japan\0"
    "Kwajalein\0"
    "Libya\0"
    "MET\0"
    "MST\0"
    "MST7MDT\0"
    "Mexico/BajaNorte\0"
    "Mexico/BajaSur\0"
    "Mexico/General\0"
    "NZ\0"
    "NZ-CHAT\0"
    "Navajo\0"
    "PRC\0"
    "PST8PDT\0"
    "Pacific/Apia\0"
    "Pacific/Auckland\0"
    "Pacific/Bougainville\0"
    "Pacific/Chatham\0"
    "Pacific/Chuuk\0"
    "Pacific/Easter\0"
    "Pacific/Efate\0"
    "Pacific/Enderbury\0"
    "Pacific/Fakaofo\0"
    "Pacific/Fiji\0"
    "Pacific/Funafuti\0"
    "Pacific/Galapagos\0"
    "Pacific/Gambier\0"
    "Pacific/Guadalcanal\0"
    "Pacific/Guam\0"
    "Pacific/Honolulu\0"
    "Pacific/Johnston\0"
    "Pacific/Kanton\0"
    "Pacific/Kiritimati\0"
    "Pacific/Kosrae\0"
    "Pacific/Kwajalein\0"
    "Pacific/Majuro\0"
    "Pacific/Marquesas\0"
    "Pacific/Midway\0"
    "Pacific/Nauru\0"
    "Pacific/Niue\0"
    "Pacific/Norfolk\0"
    "Pacific/Noumea\0"
    "Pacific/Pago_Pago\0"
    "Pacific/Palau\0"
    "Pacific/Pitcairn\0"
    "Pacific/Pohnpei\0"
    "Pacific/Ponape\0"
    "Pacific/Port_Moresby\0"
    "Pacific/Rarotonga\0"
    "Pacific/Saipan\0"
    "Pacific/Samoa\0"
    "Pacific/Tahiti\0"
    "Pacific/Tarawa\0"
    "Pacific/Tongatapu\0"
    "Pacific/Truk\0"
    "Pacific/Wake\0"
    "Pacific/Wallis\0"
    "Pacific/Yap\0"
    "Poland\0"
    "Portugal\0"
    "ROC\0"
    "ROK\0"
    "Singapore\0"
    "Turkey\0"
    "UCT\0"
    "US/Alaska\0"
    "US/Aleutian\0"
    "US/Arizona\0"
    "US/Central\0"
    "US/East-Indiana\0"
    "US/Eastern\0"
    "US/Hawaii\0"
    "US/Indiana-Starke\0"
    "US/Michigan\0"
    "US/Mountain\0"
    "US/Pacific\0"
    "US/Samoa\0"
    "UTC\0"
    "Universal\0"
    "W-SU\0"
    "WET\0"
    "Zulu\0";

const uint8_t TZ_RULE_OF[] = {
    68, 68, 60, 53, 60, 60, 68, 89, 68, 68, 52, 89, 52, 65, 0, 54, 68, 68, 60, 60, 89, 0, 68, 52,
    52, 86, 52, 60, 52, 52, 89, 89, 89, 68, 89, 52, 52, 89, 52, 86, 86, 60, 68, 60, 89, 89, 68, 68,
    89, 68, 68, 61, 53, 52, 72, 48, 49, 49, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30,
    49, 30, 66, 72, 30, 57, 49, 30, 57, 49, 32, 34, 80, 30, 80, 32, 66, 32, 30, 30, 66, 58, 57, 80,
    66, 30, 57, 30, 79, 32, 49, 68, 79, 79, 80, 67, 49, 57, 34, 57, 85, 79, 67, 30, 50, 29, 50, 67,
    49, 49, 57, 34, 32, 50, 56, 79, 67, 58, 67, 67, 58, 67, 67, 67, 67, 57, 67, 66, 30, 48, 67, 67,
    58, 49, 32, 34, 85, 67, 49, 30, 57, 32, 49, 49, 58, 79, 30, 58, 57, 48, 57, 31, 50, 57, 30, 67,
    49, 67, 67, 67, 48, 28, 58, 58, 58, 29, 58, 66, 67, 30, 79, 67, 49, 34, 32, 49, 30, 66, 58, 30,
    57, 58, 34, 30, 85, 30, 33, 49, 30, 29, 80, 48, 49, 81, 49, 49, 49, 49, 57, 57, 50, 67, 85, 67,
    49, 79, 49, 79, 66, 48, 57, 15, 13, 18, 47, 10, 82, 30, 30, 82, 5, 1, 10, 54, 5, 10, 5, 22,
    10, 10, 10, 10, 10, 5, 5, 7, 13, 13, 63, 12, 15, 75, 16, 15, 55, 55, 8, 12, 5, 12, 16, 7,
    10, 64, 62, 55, 62, 13, 70, 13, 15, 5, 91, 92, 74, 6, 22, 83, 12, 9, 9, 16, 75, 13, 15, 15,
    5, 55, 55, 19, 93, 84, 7, 64, 13, 13, 12, 10, 13, 91, 77, 5, 10, 10, 11, 5, 13, 19, 10, 77,
    55, 15, 19, 55, 10, 7, 4, 74, 12, 12, 76, 13, 93, 15, 15, 12, 18, 13, 18, 16, 11, 10, 7, 27,
    50, 90, 26, 90, 90, 54, 90, 68, 28, 68, 30, 47, 45, 46, 45, 47, 47, 44, 14, 47, 17, 46, 17, 47,
    47, 44, 51, 46, 45, 47, 47, 47, 51, 45, 34, 28, 30, 32, 54, 58, 50, 66, 67, 57, 81, 79, 57, 79,
    33, 36, 56, 64, 66, 67, 65, 73, 68, 68, 26, 41, 42, 43, 28, 30, 32, 34, 35, 37, 38, 40, 68, 2,
    18, 19, 22, 23, 24, 3, 5, 7, 10, 12, 13, 15, 16, 68, 68, 88, 88, 88, 88, 54, 54, 7, 64, 69,
    54, 54, 54, 54, 64, 54, 54, 64, 54, 73, 54, 69, 64, 69, 5, 69, 61, 64, 78, 64, 90, 54, 69, 54,
    54, 54, 64, 5, 54, 78, 64, 54, 54, 54, 54, 64, 54, 7, 54, 54, 7, 78, 54, 64, 54, 64, 54, 64,
    7, 64, 54, 54, 54, 64, 78, 54, 54, 64, 54, 25, 69, 69, 68, 68, 68, 68, 68, 71, 70, 68, 60, 12,
    13, 11, 60, 10, 7, 10, 7, 60, 7, 4, 74, 66, 76, 22, 61, 54, 79, 80, 85, 79, 57, 82, 21, 80,
    55, 85, 23, 82, 19, 21, 18, 36, 19, 23, 23, 22, 22, 35, 40, 19, 59, 71, 71, 23, 24, 19, 22, 22,
    39, 87, 22, 42, 20, 19, 87, 16, 38, 19, 19, 18, 41, 59, 87, 41, 22, 23, 18, 22, 22, 18, 54, 90,
    55, 77, 15, 5, 88, 48, 72, 79, 58, 67, 67, 71, 58, 67, 80, 85, 87, 88, 88, 78, 90, 88,
};

// America/Havana, Cuba
static const tz_change_t CH0[] = {
    {1798243200, -240}, {1825563600, -300},
};
// Asia/Gaza, Asia/Hebron
static const tz_change_t CH1[] = {
    {1798243200, 120}, {1806105600, 180}, {1824850800, 120}, {1837555200, 180}, {1856300400, 120}, {1869004800, 180},
    {1887750000, 120}, {1901059200, 180}, {1919199600, 120}, {1932508800, 180}, {1950649200, 120}, {1963958400, 180},
    {1982703600, 120}, {1995408000, 180}, {2014153200, 120}, {2026857600, 180}, {2045602800, 120}, {2058307200, 180},
    {2077052400, 120}, {2090361600, 180}, {2107897200, 120}, {2121811200, 180}, {2138742000, 120}, {2153260800, 180},
    {2168982000, 120}, {2184710400, 180}, {2199826800, 120}, {2216160000, 180}, {2230066800, 120}, {2234304000, 180},
    {2234905200, 120}, {2248214400, 180}, {2260911600, 120}, {2264544000, 180}, {2266354800, 120}, {2279664000, 180},
    {2291756400, 120}, {2295388800, 180}, {2297804400, 120}, {2311113600, 180}, {2321996400, 120}, {2326233600, 180},
    {2329254000, 120}, {2342563200, 180}, {2352841200, 120}, {2356473600, 180}, {2361308400, 120}, {2374012800, 180},
    {2383686000, 120}, {2387318400, 180}, {2392758000, 120}, {2405462400, 180}, {2413926000, 120}, {2418163200, 180},
    {2424207600, 120}, {2437516800, 180}, {2444770800, 120}, {2448403200, 180}, {2455657200, 120}, {2468966400, 180},
    {2475010800, 120}, {2479248000, 180}, {2487106800, 120}, {2500416000, 180}, {2505855600, 120}, {2509488000, 180},
    {2519161200, 120}, {2531865600, 180}, {2536700400, 120}, {2540332800, 180}, {2550610800, 120}, {2563315200, 180},
    {2566940400, 120}, {2571177600, 180}, {2582060400, 120}, {2595369600, 180}, {2597785200, 120}, {2601417600, 180},
    {2613510000, 120}, {2626819200, 180}, {2628025200, 120}, {2632262400, 180}, {2644959600, 120}, {2658268800, 180},
    {2658870000, 120}, {2663107200, 180}, {2676409200, 120}, {2693347200, 180}, {2708463600, 120}, {2724192000, 180},
    {2739913200, 120}, {2754432000, 180}, {2771362800, 120}, {2785276800, 180}, {2802812400, 120}, {2816121600, 180},
    {2834262000, 120}, {2847571200, 180}, {2866316400, 120}, {2879020800, 180}, {2897766000, 120}, {2910470400, 180},
    {2929215600, 120}, {2941920000, 180}, {2960665200, 120}, {2973974400, 180}, {2992114800, 120}, {3005424000, 180},
    {3023564400, 120}, {3036873600, 180}, {3055618800, 120}, {3068323200, 180}, {3087068400, 120}, {3099772800, 180},
    {3117913200, 120}, {3131827200, 180}, {3148758000, 120}, {3163276800, 180}, {3179602800, 120}, {3194726400, 180},
    {3209842800, 120}, {3226176000, 180}, {3240687600, 120}, {3244320000, 180}, {3244921200, 120}, {3257625600, 180},
    {3271532400, 120}, {3275164800, 180}, {3276370800, 120}, {3289075200, 180}, {3301772400, 120}, {3306009600, 180},
    {3307820400, 120}, {3321129600, 180}, {3332617200, 120}, {3336249600, 180}, {3339270000, 120}, {3352579200, 180},
    {3362857200, 120}, {3367094400, 180}, {3370719600, 120}, {3384028800, 180}, {3393702000, 120}, {3397939200, 180},
    {3402774000, 120}, {3415478400, 180}, {3424546800, 120}, {3428179200, 180}, {3434223600, 120}, {3446928000, 180},
    {3454786800, 120}, {3459024000, 180}, {3465673200, 120}, {3478982400, 180}, {3485631600, 120}, {3489264000, 180},
    {3497122800, 120}, {3510432000, 180}, {3516476400, 120}, {3520108800, 180}, {3528572400, 120}, {3541881600, 180},
    {3546716400, 120}, {3550953600, 180}, {3560022000, 120}, {3573331200, 180}, {3577561200, 120}, {3581193600, 180},
    {3592076400, 120}, {3604780800, 180}, {3607801200, 120}, {3612038400, 180}, {3623526000, 120}, {3636230400, 180},
    {3638646000, 120}, {3642883200, 180}, {3654975600, 120}, {3668284800, 180}, {3669490800, 120}, {3673123200, 180},
    {3686425200, 120},
};

const tz_fixed_t TZ_FIXED[] = {
    {"America/Havana", CH0, 2},
    {"Cuba", CH0, 2},
    {"Asia/Gaza", CH1, 181},
    {"Asia/Hebron", CH1, 181},
    {0, 0, 0},
};
