/* ==========================================================================
   DailyPakRates — Consumer-Facing Bilingual (EN + Urdu RTL) Market Engine
   ========================================================================== */

(function (global) {
  const IS_LOCAL =
    location.hostname === "localhost" ||
    location.hostname === "127.0.0.1" ||
    location.protocol === "file:";

  const DATA_BASE = IS_LOCAL
    ? "/data"
    : "https://raw.githubusercontent.com/AhsanRiaz9/dailypakrates/main/data";
  const DATA_FALLBACK = "https://cdn.jsdelivr.net/gh/AhsanRiaz9/dailypakrates@main/data";

  const TRANSLATIONS = {
    en: {
      brand_sub: "Pakistan Daily Market Rates",
      live_badge: "TODAY'S RATES",
      nav_home: "Home",
      nav_gold: "Gold & Silver",
      nav_currency: "Currency",
      nav_sabzi: "Sabzi & Rashan",
      nav_sariya: "Construction",
      nav_cars: "Cars & Petrol",
      nav_about: "About",
      nav_contact: "Contact",

      // Home Hero
      home_eyebrow: "Trusted Daily Market Prices Across Pakistan",
      home_title: "Today's Live Market Rates in Pakistan",
      home_subtitle:
        "Check daily Gold & Silver prices, USD & Riyal exchange rates, Sabzi Mandi, Fruits, Rashan, Sariya, Cement, Petrol, and New Car prices — all in one reliable place.",
      cta_gold: "Gold & Silver Rates",
      cta_currency: "USD & Forex Rates",
      cta_sabzi: "Sabzi & Rashan",

      // KPIs
      kpi_gold: "24K Gold (Per Tola)",
      kpi_usd: "US Dollar (USD)",
      kpi_petrol: "Petrol (Super)",
      kpi_sariya: "Amreli Sariya (G60)",
      per_tola: "Sarafa Bazar Rate",
      open_market: "Open Market Selling",
      per_liter: "Per Liter • Official",
      per_ton: "Per Metric Ton",

      // Sections
      sec_categories_title: "Explore Daily Market Rates",
      sec_categories_desc: "Up-to-date prices from Pakistani Sarafa Bazars, Forex Markets, Market Committees, Steel Mills, and official notifications.",
      cat_gold_tag: "Sarafa Bazar",
      cat_gold_title: "Gold & Silver (Sona & Chandi)",
      cat_gold_desc: "Today's 24K, 22K, 21K, and 18K gold rates per Tola & 10 Grams along with Silver prices across Karachi, Lahore, and Islamabad.",
      cat_currency_tag: "Open Market & Interbank",
      cat_currency_title: "Currency Exchange (USD, SAR, AED)",
      cat_currency_desc: "Daily buying & selling PKR exchange rates for US Dollar, Saudi Riyal, UAE Dirham, British Pound, Euro, and instant currency converter.",
      cat_sabzi_tag: "Morning 9:00 AM",
      cat_sabzi_title: "Sabzi, Rashan & Kissan Mandi",
      cat_sabzi_desc: "Fresh vegetables, seasonal fruits, broiler chicken, eggs, flour, sugar, pulses, plus Wheat, Cotton, Maize & Urea/DAP fertilizer rates.",
      cat_sariya_tag: "Daily 12:00 PM",
      cat_sariya_title: "Sariya, Cement, Solar & Coal",
      cat_sariya_desc: "Grade 60 & 40 steel bars, cement bags, bricks, sand, crush, tiles, paint, cables, solar panels, plus Coal, Biomass & Chemicals.",
      cat_cars_tag: "Official Rates",
      cat_cars_title: "Petrol, LPG, Cars & Motorbikes",
      cat_cars_desc: "Official Petrol, Diesel & OGRA LPG cylinder prices, trip fuel calculator, plus Suzuki, Toyota, Honda & Yamaha cars and bikes.",
      view_rates: "Check Today's Rates →",

      sec_quick_title: "Today's Market Highlights",
      sec_quick_desc: "Quickly compare today's most-searched prices across Pakistan.",
      tab_gold: "Gold & Silver",
      tab_forex: "Currency",
      tab_veg: "Sabzi & Rashan",
      tab_steel: "Sariya & Cement",
      tab_sariya_only: "Sariya (Steel)",
      tab_cement: "Cement",
      tab_cars: "New Cars",

      // Trust section (100% consumer-facing)
      sec_trust_title: "Why Families & Businesses Trust DailyPakRates",
      sec_trust_desc: "Accurate, easy-to-read Pakistani market rates checked every single day.",
      feat_1_title: "Fresh Morning & Midday Updates",
      feat_1_desc: "Sabzi Mandi rates refresh every morning at 9:00 AM, followed by Sariya, Cement, Gold, and Currency updates at midday.",
      feat_2_title: "Official Market Sources",
      feat_2_desc: "We track Sarafa Associations, Forex Exchange Companies, Market Committees, Steel Mills, and official fuel notifications.",
      feat_3_title: "Free Calculators in EN & اردو",
      feat_3_desc: "Instantly calculate gold value, currency conversions, construction material budgets, and trip fuel costs in English or Urdu.",

      // Common Table Headers & Filters
      th_item: "Item",
      th_unit: "Unit",
      th_min: "Min (PKR)",
      th_max: "Max (PKR)",
      th_avg: "Average",
      th_brand: "Brand",
      th_grade: "Grade",
      th_per_ton: "Per Ton (PKR)",
      th_per_kg: "Per Kg (PKR)",
      th_region: "Region",
      th_price: "Price (PKR)",
      th_make: "Make",
      th_model: "Model / Variant",
      th_engine: "Engine",
      th_trans: "Transmission",
      th_exfactory: "Ex-Factory Price",
      th_karat: "Purity / Karat",
      th_tola: "Per Tola (11.66g)",
      th_10g: "Per 10 Grams",
      th_gram: "Per 1 Gram",
      th_city: "City / Market",
      th_currency: "Currency",
      th_buying: "Buying (PKR)",
      th_selling: "Selling (PKR)",
      th_interbank: "Interbank (PKR)",
      th_material: "Building Material",
      search_placeholder: "Search items or brands...",
      sort_default: "Sort: Default",
      sort_low: "Price: Low to High",
      sort_high: "Price: High to Low",
      no_results: "No matching items found.",
      loading: "Loading today's rates...",
      updated_label: "Updated:",
      source_label: "Market Source:",

      // Gold Page
      gold_eyebrow: "All Pakistan Sarafa Bazar Rates",
      gold_title: "Today's Gold & Silver (Chandi) Rates in Pakistan",
      gold_subtitle: "Live 24K, 22K, 21K, and 18K gold rates per Tola, 10 Grams, and 1 Gram along with Silver rates across major Pakistani cities.",
      calc_gold_title: "Gold & Zakat Value Calculator",
      calc_gold_desc: "Calculate the instant market value of your gold jewelry or bullion in PKR.",
      lbl_gold_karat: "Select Gold Purity",
      lbl_gold_unit: "Weight Unit",
      lbl_gold_qty: "Weight Quantity",
      est_gold_val: "Estimated Gold Value",
      gold_city_title: "City-Wise Sarafa Bazar Rates",

      // Currency Page
      curr_eyebrow: "Pakistan Open Market & Interbank Forex",
      curr_title: "Today's Currency Exchange Rates in Pakistan",
      curr_subtitle: "Check daily US Dollar (USD), Saudi Riyal (SAR), UAE Dirham (AED), British Pound (GBP), and Euro rates in Pakistani Rupees.",
      calc_curr_title: "Instant Currency Converter",
      calc_curr_desc: "Convert foreign currencies into Pakistani Rupees (PKR) using today's Open Market rates.",
      lbl_curr_select: "Select Currency",
      lbl_curr_amount: "Amount",
      lbl_curr_type: "Rate Type",
      est_curr_val: "Converted Value in PKR",

      // Sabzi Page
      sabzi_eyebrow: "Daily Fresh Produce & Kitchen Essentials",
      sabzi_title: "Today's Sabzi Mandi, Fruits, Chicken & Rashan Rates",
      sabzi_subtitle: "Check daily vegetable, seasonal fruit, broiler chicken, farm eggs, flour, sugar, cooking oil, and daal prices across Pakistan.",
      pill_all: "All Items",
      pill_veg: "Vegetables",
      pill_fruits: "Fruits",
      pill_poultry: "Chicken & Eggs",
      pill_rashan: "Daily Rashan",
      pill_kissan: "Kissan & Fertilizer",

      // Sariya Page
      sariya_eyebrow: "Complete House Construction & Solar Rates",
      sariya_title: "Today's Sariya, Cement, Grey Structure, Finishing & Solar Rates",
      sariya_subtitle: "Compare Grade 60 & 40 steel bars, cement bags, bricks, sand, crush, concrete blocks, tiles, paint, cables, sanitary pipes, and Solar panels across Pakistan.",
      tab_grey_struct: "Eent, Rait, Bajri & Blocks",
      tab_finishing: "Tiles, Paint & Cables",
      tab_solar: "Solar & Energy",
      tab_industrial: "Coal, Biomass & Chemicals",
      th_category: "Category",
      calc_const_title: "Construction Cost Estimator",
      calc_const_desc: "Estimate your Sariya and Cement budget instantly using today's market rates.",
      lbl_steel_brand: "Select Steel Brand",
      lbl_steel_tons: "Steel Quantity (Metric Tons)",
      lbl_cement_brand: "Select Cement Brand",
      lbl_cement_bags: "Cement Quantity (50 Kg Bags)",
      est_total: "Estimated Total Cost",

      // Cars Page
      cars_eyebrow: "Official Fuel Notifications & Automaker Lists",
      cars_title: "Petrol, Diesel & New Car Prices in Pakistan",
      cars_subtitle: "Today's official per-liter fuel rates, trip fuel calculator, and latest ex-factory prices for Suzuki, Toyota, and Honda.",
      calc_fuel_title: "Trip Fuel Cost Calculator",
      calc_fuel_desc: "Estimate your exact travel fuel budget using today's Petrol & Diesel prices.",
      lbl_fuel_type: "Fuel Type",
      lbl_distance: "Trip Distance (KM)",
      lbl_mileage: "Vehicle Average (KM / Liter)",
      est_trip: "Estimated Fuel Cost",
      all_makes: "All Makes",
      all_trans: "All Transmissions",
      tab_new_cars: "New Cars",
      tab_bikes: "Motorbikes",

      // About Page (100% consumer-facing)
      about_eyebrow: "Pakistan's Everyday Market Companion",
      about_title: "About DailyPakRates",
      about_subtitle: "Helping Pakistani families, shoppers, builders, and travelers make smarter daily decisions with transparent, easy-to-read market prices.",
      about_schedule_title: "Daily Market Update Timings (Pakistan Standard Time)",
      about_faq_title: "Frequently Asked Questions",

      // Contact Page (100% consumer-facing)
      contact_eyebrow: "Market Desk & Reader Support",
      contact_title: "Contact DailyPakRates",
      contact_subtitle: "Want to report a local city price, suggest a new market category, or advertise with us? Send a message to our market desk below.",
      form_name: "Your Name",
      form_email: "Email Address",
      form_city: "City (e.g. Lahore, Karachi, Islamabad)",
      form_topic: "Subject",
      form_message: "Your Message or Local Rate Update",
      form_submit: "Send Message",
      form_success: "Thank you! Your message has been received by the DailyPakRates market desk.",

      // Footer
      footer_about: "DailyPakRates brings you daily Gold, Silver, Currency, Sabzi Mandi, Rashan, Construction, Petrol, and Car prices across Pakistan — clear, fast, and free.",
      footer_markets: "Daily Rates",
      footer_company: "Information",
      footer_schedule: "Daily Timings (PKT)",
      footer_sched_1: "Sabzi & Kissan: 9:00 AM",
      footer_sched_2: "Sariya & Solar: 12:00 PM",
      footer_sched_3: "Gold & Forex: 1:45 & 5:30 PM",
      footer_disclaimer: "Prices are indicative PKR market averages and may vary slightly by city and local shop.",
      footer_copy: "© 2026 DailyPakRates. All rights reserved."
    },
    ur: {
      brand_sub: "پاکستان کے روزانہ مارکیٹ ریٹس",
      live_badge: "آج کے ریٹس",
      nav_home: "ہوم",
      nav_gold: "سونا اور چاندی",
      nav_currency: "کرنسی ریٹس",
      nav_sabzi: "سبزی اور راشن",
      nav_sariya: "تعمیراتی سامان",
      nav_cars: "گاڑیاں اور پیٹرول",
      nav_about: "ہمارے بارے میں",
      nav_contact: "رابطہ کریں",

      // Home Hero
      home_eyebrow: "پاکستان بھر کے مصدقہ روزانہ مارکیٹ ریٹس",
      home_title: "پاکستان میں آج کے تازہ ترین مارکیٹ ریٹس",
      home_subtitle:
        "آج کے سونے چاندی، ڈالر اور ریال، سبزی منڈی، پھل، راشن، سریا، سیمنٹ، پیٹرول اور نئی گاڑیوں کی تازہ ترین قیمتیں ایک ہی جگہ حاصل کریں۔",
      cta_gold: "سونا اور چاندی ریٹس",
      cta_currency: "ڈالر اور کرنسی ریٹس",
      cta_sabzi: "سبزی اور راشن ریٹس",

      // KPIs
      kpi_gold: "24 قیراط سونا (فی تولہ)",
      kpi_usd: "امریکی ڈالر (USD)",
      kpi_petrol: "پیٹرول (سپر)",
      kpi_sariya: "امریلی سریا (گریڈ 60)",
      per_tola: "صرافہ بازار ریٹ",
      open_market: "اوپن مارکیٹ فروخت",
      per_liter: "فی لیٹر • سرکاری ریٹ",
      per_ton: "فی میٹرک ٹن",

      // Sections
      sec_categories_title: "آج کے تمام مارکیٹ ریٹس",
      sec_categories_desc: "پاکستان کے صرافہ بازاروں، کرنسی مارکیٹ، سبزی منڈیوں اور اسٹیل ملز کے روزانہ تازہ ریٹس۔",
      cat_gold_tag: "صرافہ بازار",
      cat_gold_title: "سونا اور چاندی کے ریٹس",
      cat_gold_desc: "24، 22، 21 اور 18 قیراط سونے کے فی تولہ اور 10 گرام ریٹس اور کراچی، لاہور و اسلام آباد کی چاندی کی قیمتیں۔",
      cat_currency_tag: "اوپن مارکیٹ اور انٹربینک",
      cat_currency_title: "کرنسی ریٹس (ڈالر، ریال، درہم)",
      cat_currency_desc: "امریکی ڈالر، سعودی ریال، اماراتی درہم، برطانوی پاؤنڈ اور یورو کے خرید و فروخت ریٹس اور فوری کرنسی کنورٹر۔",
      cat_sabzi_tag: "صبح 9:00 بجے",
      cat_sabzi_title: "سبزی، پھل، مرغی اور راشن",
      cat_sabzi_desc: "تازہ سبزیاں، موسمی پھل، برائلر مرغی، فارمی انڈے، آٹا، چینی، گھی، چاول اور دالوں کی روزانہ قیمتیں۔",
      cat_sariya_tag: "روزانہ 11:30 بجے",
      cat_sariya_title: "سریا، سیمنٹ، اینٹیں اور ریت",
      cat_sariya_desc: "گریڈ 60 اور 40 سریا، 50 کلو سیمنٹ بیگ، اول اینٹیں، مارگلہ بجری اور ریت کی قیمتیں مع تعمیراتی کیلکولیٹر۔",
      cat_cars_tag: "سرکاری ریٹس",
      cat_cars_title: "پیٹرول، ڈیزل اور نئی گاڑیاں",
      cat_cars_desc: "پیٹرول اور ڈیزل کی فی لیٹر قیمتیں، سفر کے خرچ کا کیلکولیٹر اور سوزوکی، ٹویوٹا و ہونڈا گاڑیوں کی ریٹ لسٹ۔",
      view_rates: "آج کے ریٹس دیکھیں ←",

      sec_quick_title: "آج کی مارکیٹ کا فوری جائزہ",
      sec_quick_desc: "پاکستان میں سب سے زیادہ سرچ کی جانے والی روزانہ قیمتیں فوری چیک کریں۔",
      tab_gold: "سونا اور چاندی",
      tab_forex: "کرنسی ریٹس",
      tab_veg: "سبزی اور راشن",
      tab_steel: "سریا اور سیمنٹ",
      tab_sariya_only: "سریا (اسٹیل)",
      tab_cement: "سیمنٹ",
      tab_cars: "نئی گاڑیاں",

      // Trust section
      sec_trust_title: "ڈیلی پاک ریٹس پر عوام کا اعتماد",
      sec_trust_desc: "ہر روز چیک کیے جانے والے واضح اور قابل اعتماد پاکستانی مارکیٹ ریٹس۔",
      feat_1_title: "صبح اور دوپہر تازہ اپڈیٹس",
      feat_1_desc: "سبزی منڈی صبح 9:00 بجے، سریا/سیمنٹ 11:30 بجے اور سونا/کرنسی دوپہر 12:00 بجے روزانہ اپڈیٹ ہوتے ہیں۔",
      feat_2_title: "مصدقہ مارکیٹ ذرائع",
      feat_2_desc: "صرافہ ایسوسی ایشن، فاریکس مارکیٹ، مارکیٹ کمیٹیوں، اسٹیل ملز اور سرکاری نوٹیفکیشنز سے حاصل کردہ ریٹس۔",
      feat_3_title: "مفت اردو اور انگلش کیلکولیٹرز",
      feat_3_desc: "سونے کی قیمت، کرنسی کنورژن، گھر کی تعمیر کا خرچ اور پیٹرول کا بجٹ اردو یا انگلش میں فوری معلوم کریں۔",

      // Common Table Headers & Filters
      th_item: "آئٹم",
      th_unit: "یونٹ",
      th_min: "کم از کم (PKR)",
      th_max: "زیادہ سے زیادہ (PKR)",
      th_avg: "اوسط قیمت",
      th_brand: "برانڈ",
      th_grade: "گریڈ",
      th_per_ton: "فی ٹن (PKR)",
      th_per_kg: "فی کلو (PKR)",
      th_region: "علاقہ",
      th_price: "قیمت (PKR)",
      th_make: "کمپنی",
      th_model: "ماڈل / ویرینٹ",
      th_engine: "انجن",
      th_trans: "ٹرانسمیشن",
      th_exfactory: "ایکس فیکٹری قیمت",
      th_karat: "قیراط / خالص پن",
      th_tola: "فی تولہ (11.66 گرام)",
      th_10g: "فی 10 گرام",
      th_gram: "فی 1 گرام",
      th_city: "شہر / بازار",
      th_currency: "کرنسی",
      th_buying: "خرید (PKR)",
      th_selling: "فروخت (PKR)",
      th_interbank: "انٹربینک (PKR)",
      th_material: "تعمیراتی میٹریل",
      search_placeholder: "آئٹم یا برانڈ تلاش کریں...",
      sort_default: "ترتیب: ڈیفالٹ",
      sort_low: "قیمت: کم سے زیادہ",
      sort_high: "قیمت: زیادہ سے کم",
      no_results: "کوئی متعلقہ آئٹم نہیں ملا۔",
      loading: "آج کے ریٹس لوڈ ہو رہے ہیں...",
      updated_label: "آخری اپڈیٹ:",
      source_label: "مارکیٹ ذریعہ:",

      // Gold Page
      gold_eyebrow: "آل پاکستان صرافہ بازار ریٹس",
      gold_title: "پاکستان میں آج سونے اور چاندی کی قیمتیں",
      gold_subtitle: "24، 22، 21 اور 18 قیراط سونے کے فی تولہ، 10 گرام اور 1 گرام ریٹس اور تمام بڑے شہروں کے صرافہ بازار کی قیمتیں۔",
      calc_gold_title: "سونا اور زکوٰۃ ویلیو کیلکولیٹر",
      calc_gold_desc: "آج کے صرافہ ریٹ کے مطابق اپنے سونے کی فوری قیمت پاکستانی روپے میں معلوم کریں۔",
      lbl_gold_karat: "سونے کا قیراط منتخب کریں",
      lbl_gold_unit: "وزن کا یونٹ",
      lbl_gold_qty: "وزن کی مقدار",
      est_gold_val: "سونے کی اندازاً قیمت",
      gold_city_title: "شہر کے لحاظ سے صرافہ بازار ریٹس",

      // Currency Page
      curr_eyebrow: "پاکستان اوپن مارکیٹ اور انٹربینک ریٹس",
      curr_title: "پاکستان میں آج کے کرنسی ایکسچینج ریٹس",
      curr_subtitle: "امریکی ڈالر، سعودی ریال، اماراتی درہم، برطانوی پاؤنڈ اور یورو کی آج کی پاکستانی روپے میں قیمتیں۔",
      calc_curr_title: "فوری کرنسی کنورٹر",
      calc_curr_desc: "آج کے اوپن مارکیٹ ریٹ کے مطابق غیر ملکی کرنسی کو پاکستانی روپے میں تبدیل کریں۔",
      lbl_curr_select: "کرنسی منتخب کریں",
      lbl_curr_amount: "رقم درج کریں",
      lbl_curr_type: "ریٹ کی قسم",
      est_curr_val: "پاکستانی روپے میں کل رقم",

      // Sabzi Page
      sabzi_eyebrow: "تازہ سبزیاں، پھل اور گھریلو راشن",
      sabzi_title: "آج کے سبزی منڈی، پھل، مرغی اور راشن کے ریٹس",
      sabzi_subtitle: "پاکستان بھر میں سبزیوں، موسمی پھلوں، برائلر مرغی، انڈے، آٹا، چینی، گھی اور دالوں کی روزانہ قیمتیں۔",
      pill_all: "تمام آئٹمز",
      pill_veg: "سبزیاں",
      pill_fruits: "پھل",
      pill_poultry: "مرغی اور انڈے",
      pill_rashan: "روزمرہ راشن",
      pill_kissan: "غلہ منڈی اور کھاد",

      // Sariya Page
      sariya_eyebrow: "گھر کی تعمیر اور سولر کے مکمل ریٹس",
      sariya_title: "آج کے سریا، سیمنٹ، اینٹیں، پینٹ، کیبلز اور سولر ریٹس",
      sariya_subtitle: "گریڈ 60 اور 40 سریا، سیمنٹ، اینٹیں، ریت، بجری، بلاکس، ٹائلز، پینٹ، بجلی کی تاریں، سینیٹری پائپس اور سولر پینلز کی تازہ قیمتیں۔",
      tab_grey_struct: "اینٹیں، ریت، بجری اور بلاکس",
      tab_finishing: "ٹائلز، پینٹ اور کیبلز",
      tab_solar: "سولر پینلز اور انورٹر",
      tab_industrial: "کوئلہ، بائیو ماس اور کیمیکل",
      th_category: "کیٹیگری",
      calc_const_title: "تعمیراتی لاگت کیلکولیٹر",
      calc_const_desc: "آج کے ریٹس کے مطابق اپنے سریا اور سیمنٹ کے کل خرچ کا فوری اندازہ لگائیں۔",
      lbl_steel_brand: "اسٹیل برانڈ منتخب کریں",
      lbl_steel_tons: "سریا کی مقدار (میٹرک ٹن)",
      lbl_cement_brand: "سیمنٹ برانڈ منتخب کریں",
      lbl_cement_bags: "سیمنٹ بیگز کی تعداد (50 کلو)",
      est_total: "اندازاً کل لاگت",

      // Cars Page
      cars_eyebrow: "سرکاری فیول ریٹس اور آٹو ریٹ لسٹ",
      cars_title: "پاکستان میں پیٹرول، ڈیزل اور نئی گاڑیوں کی قیمتیں",
      cars_subtitle: "فی لیٹر پیٹرول اور ڈیزل کی سرکاری قیمتیں، سفر کا خرچ کیلکولیٹر اور سوزوکی، ٹویوٹا و ہونڈا کی نئی ریٹ لسٹ۔",
      calc_fuel_title: "سفر کے پیٹرول خرچ کا کیلکولیٹر",
      calc_fuel_desc: "آج کے پیٹرول اور ڈیزل ریٹس کے مطابق اپنے سفر کے ایندھن کا خرچ معلوم کریں۔",
      lbl_fuel_type: "ایندھن کی قسم",
      lbl_distance: "سفر کا فاصلہ (کلومیٹر)",
      lbl_mileage: "گاڑی کی ایوریج (کلومیٹر / لیٹر)",
      est_trip: "اندازاً ایندھن کا خرچ",
      all_makes: "تمام کمپنیاں",
      all_trans: "تمام ٹرانسمیشن",
      tab_new_cars: "نئی گاڑیاں",
      tab_bikes: "موٹر سائیکلز",

      // About Page
      about_eyebrow: "پاکستان کا روزمرہ مارکیٹ رہنما",
      about_title: "ڈیلی پاک ریٹس کے بارے میں",
      about_subtitle: "پاکستانی خاندانوں، خریداروں، تعمیراتی ماہرین اور مسافروں کو روزانہ درست اور آسان مارکیٹ قیمتیں فراہم کرنے کا پلیٹ فارم۔",
      about_schedule_title: "روزانہ مارکیٹ ریٹس کے اوقات (پاکستانی وقت)",
      about_faq_title: "اکثر پوچھے جانے والے سوالات",

      // Contact Page
      contact_eyebrow: "مارکیٹ ڈیسک اور قارئین سپورٹ",
      contact_title: "ڈیلی پاک ریٹس سے رابطہ کریں",
      contact_subtitle: "اپنے شہر کا ریٹ بتانا ہو، کوئی نئی کیٹیگری تجویز کرنی ہو یا اشتہار کے لیے رابطہ کرنا ہو تو نیچے پیغام بھیجیں۔",
      form_name: "آپ کا نام",
      form_email: "ای میل ایڈریس",
      form_city: "شہر (مثلاً لاہور، کراچی، اسلام آباد)",
      form_topic: "موضوع",
      form_message: "آپ کا پیغام یا مقامی ریٹ کی اطلاع",
      form_submit: "پیغام بھیجیں",
      form_success: "شکریہ! آپ کا پیغام ڈیلی پاک ریٹس مارکیٹ ڈیسک کو موصول ہو گیا ہے۔",

      // Footer
      footer_about: "ڈیلی پاک ریٹس پاکستان میں سونے، چاندی، کرنسی، سبزی منڈی، راشن، تعمیراتی سامان، پیٹرول اور گاڑیوں کی روزانہ قیمتیں مفت فراہم کرتا ہے۔",
      footer_markets: "روزانہ ریٹس",
      footer_company: "معلومات",
      footer_schedule: "روزانہ اوقات (PKT)",
      footer_sched_1: "سبزی اور راشن: صبح 9:00 بجے",
      footer_sched_2: "سریا اور سیمنٹ: صبح 11:30 بجے",
      footer_sched_3: "سونا اور کرنسی: دوپہر 12:00 بجے",
      footer_disclaimer: "قیمتیں پاکستانی روپے (PKR) میں اوسط ہیں اور شہر یا دکان کے مطابق معمولی فرق ہو سکتا ہے۔",
      footer_copy: "© 2026 ڈیلی پاک ریٹس۔ جملہ حقوق محفوظ ہیں۔"
    }
  };

  const cache = {};
  let currentLang = localStorage.getItem("dpr_lang") === "ur" ? "ur" : "en";
  let currentTheme = localStorage.getItem("dpr_theme") === "dark" ? "dark" : "light";

  function applyTheme(theme) {
    currentTheme = theme === "dark" ? "dark" : "light";
    localStorage.setItem("dpr_theme", currentTheme);
    document.documentElement.setAttribute("data-theme", currentTheme);
    const btn = document.getElementById("theme-toggle-btn");
    if (btn) {
      btn.textContent = currentTheme === "dark" ? "☀️" : "🌙";
      btn.setAttribute("title", currentTheme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode");
    }
  }

  function mountGotoTop() {
    if (document.getElementById("dpr-goto-top")) return;
    const btn = document.createElement("button");
    btn.id = "dpr-goto-top";
    btn.type = "button";
    btn.className = "goto-top";
    btn.setAttribute("aria-label", "Back to top");
    btn.setAttribute("title", "Back to top");
    btn.textContent = "↑";
    btn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
    document.body.appendChild(btn);

    window.addEventListener("scroll", () => {
      btn.classList.toggle("visible", window.scrollY > 260);
    }, { passive: true });
  }

  function t(key) {
    return (TRANSLATIONS[currentLang] && TRANSLATIONS[currentLang][key]) || TRANSLATIONS.en[key] || key;
  }

  function formatPKR(val, decimals) {
    const n = Number(val || 0);
    const formatted = n.toLocaleString("en-PK", {
      minimumFractionDigits: decimals || 0,
      maximumFractionDigits: decimals || 0
    });
    return currentLang === "ur" ? "روپے " + formatted : "Rs. " + formatted;
  }

  function formatPKT(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (isNaN(d.getTime())) return iso;
    return d.toLocaleString("en-PK", {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: "Asia/Karachi"
    }) + " PKT";
  }

  async function loadCategory(cat) {
    if (cache[cat]) return cache[cat];
    const bust = `?v=${Date.now()}`;
    let res;
    try {
      res = await fetch(`${DATA_BASE}/${cat}.json${bust}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
    } catch (_) {
      if (IS_LOCAL) throw _;
      res = await fetch(`${DATA_FALLBACK}/${cat}.json${bust}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
    }
    const data = await res.json();
    cache[cat] = data;
    return data;
  }

  async function loadAll() {
    const [gold, currency, sabzi, sariya, cars] = await Promise.all([
      loadCategory("gold").catch(() => null),
      loadCategory("currency").catch(() => null),
      loadCategory("sabzi").catch(() => null),
      loadCategory("sariya").catch(() => null),
      loadCategory("cars").catch(() => null)
    ]);
    return { gold, currency, sabzi, sariya, cars };
  }

  function applyLanguage(lang) {
    currentLang = lang === "ur" ? "ur" : "en";
    localStorage.setItem("dpr_lang", currentLang);
    document.documentElement.lang = currentLang;
    document.documentElement.dir = currentLang === "ur" ? "rtl" : "ltr";

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.getAttribute("data-i18n"));
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      el.setAttribute("placeholder", t(el.getAttribute("data-i18n-placeholder")));
    });
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-lang") === currentLang);
    });

    global.dispatchEvent(new CustomEvent("dpr:langchange", { detail: { lang: currentLang } }));
  }

  function populateTicker(all) {
    const track = document.getElementById("dpr-ticker-track");
    if (!track) return;
    const isUr = currentLang === "ur";
    const items = [];
    if (all.gold?.sections?.gold_rates?.length) {
      const g = all.gold.sections.gold_rates[0];
      items.push(`<span>${isUr ? "سونا 24K" : "Gold 24K"}: <strong class="num">${formatPKR(g.per_tola)}</strong></span>`);
    }
    if (all.currency?.sections?.forex_rates?.length) {
      const u = all.currency.sections.forex_rates[0];
      items.push(`<span>USD: <strong class="num">${formatPKR(u.selling, 2)}</strong></span>`);
    }
    if (all.cars?.sections?.fuel_prices?.length) {
      const p = all.cars.sections.fuel_prices[0];
      items.push(`<span>${isUr ? "پیٹرول" : "Petrol"}: <strong class="num">${formatPKR(p.price, 2)}</strong></span>`);
    }
    if (all.sariya?.sections?.sariya_brands?.length) {
      const s = all.sariya.sections.sariya_brands[0];
      items.push(`<span>${isUr ? "سریا" : "Sariya"}: <strong class="num">${formatPKR(s.price_per_ton)}</strong></span>`);
    }
    if (all.sabzi?.sections?.chicken_eggs?.length) {
      const ch = all.sabzi.sections.chicken_eggs[1] || all.sabzi.sections.chicken_eggs[0];
      items.push(`<span>${isUr ? "مرغی" : "Chicken"}: <strong class="num">${formatPKR(ch.avg_price)}</strong></span>`);
    }
    track.innerHTML = items.map((html) => `<div class="ticker-item">${html}</div>`).join("");
  }

  function renderChrome(activePage) {
    const headerMount = document.getElementById("site-header-mount");
    const footerMount = document.getElementById("site-footer-mount");

    const navItems = [
      { id: "home", href: "index.html", key: "nav_home" },
      { id: "gold", href: "gold.html", key: "nav_gold" },
      { id: "currency", href: "currency.html", key: "nav_currency" },
      { id: "sabzi", href: "sabzi.html", key: "nav_sabzi" },
      { id: "sariya", href: "sariya.html", key: "nav_sariya" },
      { id: "cars", href: "cars.html", key: "nav_cars" },
      { id: "about", href: "about.html", key: "nav_about" },
      { id: "contact", href: "contact.html", key: "nav_contact" }
    ];

    if (headerMount) {
      headerMount.innerHTML = `
        <div class="ticker-bar">
          <div class="ticker-inner">
            <span class="ticker-badge"><span class="pulse-dot"></span><span data-i18n="live_badge">TODAY'S RATES</span></span>
            <div id="dpr-ticker-track" class="ticker-track">
              <div class="ticker-item" data-i18n="loading">Loading today's rates...</div>
            </div>
          </div>
        </div>
        <header class="site-header">
          <div class="container nav-row">
            <a href="index.html" class="brand-link">
              <img src="assets/images/logo.svg" alt="DailyPakRates" width="38" height="38" style="border-radius:10px; flex-shrink:0;" />
              <span>
                DailyPakRates
                <span class="brand-sub" data-i18n="brand_sub">Pakistan Daily Market Rates</span>
              </span>
            </a>

            <nav id="main-nav" class="nav-links" aria-label="Main Navigation">
              ${navItems
                .map(
                  (n) =>
                    `<a href="${n.href}" class="nav-link ${activePage === n.id ? "active" : ""}" data-i18n="${n.key}"></a>`
                )
                .join("")}
            </nav>

            <div class="header-actions">
              <button type="button" id="theme-toggle-btn" class="theme-btn" aria-label="Toggle Dark Mode">🌙</button>
              <div class="lang-switch" role="group" aria-label="Language Switcher">
                <button type="button" class="lang-btn" data-lang="en">EN</button>
                <button type="button" class="lang-btn" data-lang="ur">اردو</button>
              </div>
              <button type="button" id="mobile-menu-btn" class="menu-toggle" aria-label="Toggle Menu">☰</button>
            </div>
          </div>
        </header>
      `;

      headerMount.querySelectorAll(".lang-btn").forEach((btn) => {
        btn.addEventListener("click", () => applyLanguage(btn.getAttribute("data-lang")));
      });

      const themeBtn = document.getElementById("theme-toggle-btn");
      if (themeBtn) {
        themeBtn.addEventListener("click", () => applyTheme(currentTheme === "dark" ? "light" : "dark"));
      }

      const menuBtn = document.getElementById("mobile-menu-btn");
      const navEl = document.getElementById("main-nav");
      if (menuBtn && navEl) {
        menuBtn.addEventListener("click", () => navEl.classList.toggle("open"));
      }
    }

    if (footerMount) {
      footerMount.innerHTML = `
        <footer class="site-footer">
          <div class="container">
            <div class="footer-grid">
              <div>
                <div class="footer-brand">
                  <img src="assets/images/logo.svg" alt="DailyPakRates" width="34" height="34" style="border-radius:9px;" /> DailyPakRates
                </div>
                <p style="margin:0; font-size:0.9rem; line-height:1.7;" data-i18n="footer_about"></p>
              </div>
              <div class="footer-col">
                <h4 data-i18n="footer_markets">Daily Rates</h4>
                <ul class="footer-links">
                  <li><a href="gold.html" data-i18n="nav_gold">Gold &amp; Silver</a></li>
                  <li><a href="currency.html" data-i18n="nav_currency">Currency</a></li>
                  <li><a href="sabzi.html" data-i18n="nav_sabzi">Sabzi &amp; Rashan</a></li>
                  <li><a href="sariya.html" data-i18n="nav_sariya">Construction</a></li>
                  <li><a href="cars.html" data-i18n="nav_cars">Cars &amp; Petrol</a></li>
                </ul>
              </div>
              <div class="footer-col">
                <h4 data-i18n="footer_company">Information</h4>
                <ul class="footer-links">
                  <li><a href="index.html" data-i18n="nav_home">Home</a></li>
                  <li><a href="about.html" data-i18n="nav_about">About</a></li>
                  <li><a href="contact.html" data-i18n="nav_contact">Contact</a></li>
                  <li><a href="privacy-policy.html">Privacy Policy</a></li>
                  <li><a href="disclaimer.html">Disclaimer</a></li>
                </ul>
              </div>
              <div class="footer-col">
                <h4 data-i18n="footer_schedule">Daily Timings (PKT)</h4>
                <ul class="footer-links">
                  <li data-i18n="footer_sched_1"></li>
                  <li data-i18n="footer_sched_2"></li>
                  <li data-i18n="footer_sched_3"></li>
                </ul>
              </div>
            </div>
            <div class="footer-bottom">
              <span data-i18n="footer_copy"></span>
              <span data-i18n="footer_disclaimer"></span>
            </div>
          </div>
        </footer>
      `;
    }

    applyTheme(currentTheme);
    applyLanguage(currentLang);
    mountGotoTop();
    loadAll().then((all) => {
      populateTicker(all);
      global.addEventListener("dpr:langchange", () => populateTicker(all));
    });
  }

  const IMG_BASE = IS_LOCAL
    ? "/assets/images"
    : "https://cdn.jsdelivr.net/gh/AhsanRiaz9/dailypakrates@main/assets/images";

  function getItemImage(name, fallbackCat) {
    const s = (name || "").toLowerCase();

    // Solar & Energy (exact individual match)
    if (s.includes("inverter") || s.includes("inverex") || s.includes("knox")) return `${IMG_BASE}/items/solar-inverter.jpg`;
    if (s.includes("battery") || s.includes("tubular") || s.includes("phoenix")) return `${IMG_BASE}/items/battery.jpg`;
    if (s.includes("solar") || s.includes("longi") || s.includes("jinko") || s.includes("canadian") || s.includes("ja solar")) return `${IMG_BASE}/items/solar-panel.jpg`;

    // Finishing & Sanitary (exact individual match)
    if (s.includes("marble")) return `${IMG_BASE}/items/marble.jpg`;
    if (s.includes("tuff")) return `${IMG_BASE}/items/tuff-tiles.jpg`;
    if (s.includes("tile")) return `${IMG_BASE}/items/tiles.jpg`;
    if (s.includes("paint") || s.includes("emulsion") || s.includes("weather shield") || s.includes("dulux") || s.includes("berger") || s.includes("brighto")) return `${IMG_BASE}/items/paint.jpg`;
    if (s.includes("cable") || s.includes("coil") || s.includes("wire")) return `${IMG_BASE}/items/cables.jpg`;
    if (s.includes("water tank") || s.includes("tank")) return `${IMG_BASE}/items/water-tank.jpg`;
    if (s.includes("pipe") || s.includes("pprc") || s.includes("upvc")) return `${IMG_BASE}/items/pipes.jpg`;

    // Grey Structure, Steel & Cement (exact individual match)
    if (s.includes("brick") || s.includes("eent")) return `${IMG_BASE}/items/bricks.jpg`;
    if (s.includes("sand") || s.includes("rait")) return `${IMG_BASE}/items/sand.jpg`;
    if (s.includes("crush") || s.includes("bajri")) return `${IMG_BASE}/items/crush.jpg`;
    if (s.includes("block")) return `${IMG_BASE}/items/concrete-block.jpg`;
    if (s.includes("cement")) return `${IMG_BASE}/items/cement-bag.jpg`;
    if (s.includes("steel") || s.includes("sariya")) return `${IMG_BASE}/items/steel-rebar.jpg`;

    // Gold & Silver (exact individual match)
    if (s.includes("silver") || s.includes("chandi")) return `${IMG_BASE}/items/silver-bar.jpg`;
    if (s.includes("gold") || fallbackCat === "gold") return `${IMG_BASE}/items/gold-bar.jpg`;

    // Fuel & LPG Cylinders
    if (s.includes("lpg") || s.includes("cylinder")) return `${IMG_BASE}/items/lpg-cylinder.jpg`;
    if (s.includes("petrol") || s.includes("diesel") || s.includes("kerosene")) return `${IMG_BASE}/items/fuel-pump.jpg`;

    // Industrial Commodities (Coal, Biomass, Chemicals)
    if (s.includes("coal") || s.includes("koyla")) return `${IMG_BASE}/items/coal.jpg`;
    if (s.includes("biomass") || s.includes("husk") || s.includes("pellet") || s.includes("corn cob")) return `${IMG_BASE}/items/biomass.jpg`;
    if (s.includes("caustic") || s.includes("soda ash") || s.includes("pvc") || s.includes("sulfuric") || s.includes("chemical")) return `${IMG_BASE}/items/chemicals.jpg`;

    // Motorbikes
    if (s.includes("cd 70") || s.includes("pridor")) return `${IMG_BASE}/items/bike-cd70.jpg`;
    if (s.includes("cg 125")) return `${IMG_BASE}/items/bike-cg125.jpg`;
    if (s.includes("ybr") || s.includes("yamaha")) return `${IMG_BASE}/items/bike-ybr125.jpg`;
    if (s.includes("gd 110") || s.includes("gs 150")) return `${IMG_BASE}/items/bike-suzuki.jpg`;

    // Kissan Mandi & Fertilizers
    if (s.includes("wheat") || s.includes("gandum") || s.includes("paddy") || s.includes("dhan")) return `${IMG_BASE}/items/wheat-grain.jpg`;
    if (s.includes("cotton") || s.includes("kapas")) return `${IMG_BASE}/items/cotton.jpg`;
    if (s.includes("maize") || s.includes("makai") || s.includes("corn")) return `${IMG_BASE}/items/maize.jpg`;
    if (s.includes("urea") || s.includes("dap") || s.includes("nitrophos") || s.includes("fertilizer")) return `${IMG_BASE}/items/fertilizer.jpg`;
    if (s.includes("sugarcane") || s.includes("ganna")) return `${IMG_BASE}/items/sugar.jpg`;

    // Individual Cars
    if (s.includes("alto")) return `${IMG_BASE}/items/suzuki-alto.jpg`;
    if (s.includes("cultus")) return `${IMG_BASE}/items/suzuki-cultus.jpg`;
    if (s.includes("swift")) return `${IMG_BASE}/items/suzuki-swift.jpg`;
    if (s.includes("yaris")) return `${IMG_BASE}/items/toyota-yaris.jpg`;
    if (s.includes("corolla cross")) return `${IMG_BASE}/items/toyota-cross.jpg`;
    if (s.includes("corolla")) return `${IMG_BASE}/items/toyota-corolla.jpg`;
    if (s.includes("city")) return `${IMG_BASE}/items/honda-city.jpg`;
    if (s.includes("civic")) return `${IMG_BASE}/items/honda-civic.jpg`;

    // Individual Vegetables
    if (s.includes("potato") || s.includes("aloo")) return `${IMG_BASE}/items/potato.jpg`;
    if (s.includes("onion") || s.includes("piyaz")) return `${IMG_BASE}/items/onion.jpg`;
    if (s.includes("tomato") || s.includes("tamatar")) return `${IMG_BASE}/items/tomato.jpg`;
    if (s.includes("garlic") || s.includes("lehsan")) return `${IMG_BASE}/items/garlic-ginger.jpg`;
    if (s.includes("ginger") || s.includes("adrak")) return `${IMG_BASE}/items/ginger.jpg`;
    if (s.includes("chili") || s.includes("mirch")) return `${IMG_BASE}/items/green-veg.jpg`;
    if (s.includes("cauliflower") || s.includes("gobhi")) return `${IMG_BASE}/items/cauliflower.jpg`;
    if (s.includes("pea") || s.includes("matar")) return `${IMG_BASE}/items/peas.jpg`;
    if (s.includes("spinach") || s.includes("palak")) return `${IMG_BASE}/items/green-veg.jpg`;
    if (s.includes("carrot") || s.includes("gajar")) return `${IMG_BASE}/items/carrot.jpg`;

    // Individual Fruits
    if (s.includes("apple")) return `${IMG_BASE}/items/apple-fruit.jpg`;
    if (s.includes("banana") || s.includes("kela")) return `${IMG_BASE}/items/banana.jpg`;
    if (s.includes("kinnow") || s.includes("malta")) return `${IMG_BASE}/items/kinnow.jpg`;
    if (s.includes("guava") || s.includes("amrood")) return `${IMG_BASE}/items/guava.jpg`;
    if (s.includes("pomegranate") || s.includes("anar")) return `${IMG_BASE}/items/apple-fruit.jpg`;

    // Poultry & Eggs
    if (s.includes("chicken") || s.includes("broiler")) return `${IMG_BASE}/items/chicken.jpg`;
    if (s.includes("egg") || s.includes("anday")) return `${IMG_BASE}/items/eggs.jpg`;

    // Daily Rashan / Grocery
    if (s.includes("flour") || s.includes("atta")) return `${IMG_BASE}/items/flour.jpg`;
    if (s.includes("sugar") || s.includes("cheeni")) return `${IMG_BASE}/items/sugar.jpg`;
    if (s.includes("oil") || s.includes("ghee")) return `${IMG_BASE}/items/oil.jpg`;
    if (s.includes("rice") || s.includes("basmati") || s.includes("chawal")) return `${IMG_BASE}/items/rice.jpg`;
    if (s.includes("daal") || s.includes("lentil")) return `${IMG_BASE}/items/daal.jpg`;
    if (s.includes("milk") || s.includes("doodh")) return `${IMG_BASE}/items/milk.jpg`;

    if (fallbackCat === "sariya") return `${IMG_BASE}/items/steel-rebar.jpg`;
    if (fallbackCat === "cars") return `${IMG_BASE}/cars-banner.jpg`;
    if (fallbackCat === "fruits") return `${IMG_BASE}/fruits-card.jpg`;
    if (fallbackCat === "currency") return `${IMG_BASE}/currency-banner.jpg`;
    return `${IMG_BASE}/sabzi-banner.jpg`;
  }

  function renderItemCell(primary, secondary, matchName, fallbackCat) {
    const src = getItemImage(matchName || primary, fallbackCat);
    return `<div class="item-cell">
      <img class="item-thumb" src="${src}" alt="${primary}" loading="lazy" />
      <div>
        <span class="item-primary">${primary}</span>
        ${secondary ? `<span class="item-secondary">${secondary}</span>` : ""}
      </div>
    </div>`;
  }

  global.DPR = {
    t,
    getLang: () => currentLang,
    applyLanguage,
    formatPKR,
    formatPKT,
    getItemImage,
    renderItemCell,
    loadCategory,
    loadAll,
    renderChrome
  };
})(window);
