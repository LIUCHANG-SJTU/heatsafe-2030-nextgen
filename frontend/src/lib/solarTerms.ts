// Pure astronomical 24 Solar Terms calculator (UNESCO Intangible Cultural Heritage, 2016).
// Approximates the Sun's geocentric ecliptic longitude (VSOP-derived low-order series,
// accuracy ~0.1 deg — sufficient to identify the active 15-degree solar term).

export interface SolarTermInfo {
  index: number; // 0 = Vernal Equinox (0°), 1 = Qingming (15°), ...
  longitudeDeg: number; // continuous solar longitude [0, 360)
  termDeg: number; // start degree of current term (multiple of 15)
  zh: string;
  pinyin: string;
  en: string;
  heatSeason: boolean;
  noteZh: string;
  noteEn: string;
}

const TERMS: Array<{ deg: number; zh: string; pinyin: string; en: string; heat?: boolean }> = [
  { deg: 0, zh: "春分", pinyin: "Chūnfēn", en: "Spring Equinox" },
  { deg: 15, zh: "清明", pinyin: "Qīngmíng", en: "Clear and Bright" },
  { deg: 30, zh: "谷雨", pinyin: "Gǔyǔ", en: "Grain Rain" },
  { deg: 45, zh: "立夏", pinyin: "Lìxià", en: "Start of Summer", heat: true },
  { deg: 60, zh: "小满", pinyin: "Xiǎomǎn", en: "Grain Buds", heat: true },
  { deg: 75, zh: "芒种", pinyin: "Mángzhòng", en: "Grain in Ear", heat: true },
  { deg: 90, zh: "夏至", pinyin: "Xiàzhì", en: "Summer Solstice", heat: true },
  { deg: 105, zh: "小暑", pinyin: "Xiǎoshǔ", en: "Minor Heat", heat: true },
  { deg: 120, zh: "大暑", pinyin: "Dàshǔ", en: "Major Heat", heat: true },
  { deg: 135, zh: "立秋", pinyin: "Lìqiū", en: "Start of Autumn", heat: true },
  { deg: 150, zh: "处暑", pinyin: "Chǔshǔ", en: "End of Heat", heat: true },
  { deg: 165, zh: "白露", pinyin: "Báilù", en: "White Dew" },
  { deg: 180, zh: "秋分", pinyin: "Qiūfēn", en: "Autumn Equinox" },
  { deg: 195, zh: "寒露", pinyin: "Hánlù", en: "Cold Dew" },
  { deg: 210, zh: "霜降", pinyin: "Shuāngjiàng", en: "Frost's Descent" },
  { deg: 225, zh: "立冬", pinyin: "Lìdōng", en: "Start of Winter" },
  { deg: 240, zh: "小雪", pinyin: "Xiǎoxuě", en: "Minor Snow" },
  { deg: 255, zh: "大雪", pinyin: "Dàxuě", en: "Major Snow" },
  { deg: 270, zh: "冬至", pinyin: "Dōngzhì", en: "Winter Solstice" },
  { deg: 285, zh: "小寒", pinyin: "Xiǎohán", en: "Minor Cold" },
  { deg: 300, zh: "大寒", pinyin: "Dàhán", en: "Major Cold" },
  { deg: 315, zh: "立春", pinyin: "Lìchūn", en: "Start of Spring" },
  { deg: 330, zh: "雨水", pinyin: "Yǔshuǐ", en: "Rain Water" },
  { deg: 345, zh: "惊蛰", pinyin: "Jīngzhé", en: "Awakening of Insects" },
];

export function solarLongitudeDeg(date: Date = new Date()): number {
  const jd = date.getTime() / 86_400_000 + 2440587.5;
  const n = jd - 2451545.0;
  const L = ((280.46 + 0.9856474 * n) % 360 + 360) % 360;
  const gRad = ((((357.528 + 0.9856003 * n) % 360) + 360) % 360) * (Math.PI / 180);
  const lambda = L + 1.915 * Math.sin(gRad) + 0.02 * Math.sin(2 * gRad);
  return ((lambda % 360) + 360) % 360;
}

export function getActiveSolarTerm(date: Date = new Date()): SolarTermInfo {
  const lon = solarLongitudeDeg(date);
  const idx = Math.floor(lon / 15) % 24;
  const t = TERMS[idx];
  const isHeat = Boolean(t.heat);
  return {
    index: idx,
    longitudeDeg: Number(lon.toFixed(1)),
    termDeg: t.deg,
    zh: t.zh,
    pinyin: t.pinyin,
    en: t.en,
    heatSeason: isHeat,
    noteZh: isHeat
      ? "UNESCO 人类非遗气候标尺 · 高温防暑重点监测季"
      : "UNESCO 人类非遗气候标尺 · 非盛夏基准参考季",
    noteEn: isHeat
      ? "UNESCO Heritage Climate Marker · Active Heat-Resilience Season"
      : "UNESCO Heritage Climate Marker · Baseline Reference Season",
  };
}
