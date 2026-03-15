import json

with open(r"C:\Users\albea\Downloads\chart_data.json") as f:
    d = json.load(f)

ll_json = json.dumps(d["ll"])

lines = []
lines.append('<!DOCTYPE html>')
lines.append('<html lang="en">')
lines.append('<head>')
lines.append('<meta charset="UTF-8">')
lines.append('<meta name="viewport" content="width=device-width, initial-scale=1.0">')
lines.append('<title>LA County Industrial and Warehouse Parcels Dashboard</title>')
lines.append('<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>')
lines.append('<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>')
lines.append('<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>')
lines.append('<style>')
lines.append('*{margin:0;padding:0;box-sizing:border-box}')
lines.append('body{font-family:Segoe UI,system-ui,sans-serif;background:#0f1117;color:#e1e4e8}')
lines.append('.header{background:linear-gradient(135deg,#1a1f2e,#0d1117);padding:28px 40px;border-bottom:1px solid #21262d}')
lines.append('.header h1{font-size:26px;font-weight:700;color:#f0f6fc}')
lines.append('.header p{color:#8b949e;margin-top:6px;font-size:14px}')
lines.append('.stats-row{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;padding:24px 40px}')
lines.append('.stat-card{background:#161b22;border:1px solid #21262d;border-radius:12px;padding:20px 24px}')
lines.append('.stat-card .label{font-size:12px;color:#8b949e;text-transform:uppercase;letter-spacing:.8px;margin-bottom:6px}')
lines.append('.stat-card .value{font-size:32px;font-weight:700;color:#58a6ff}')
lines.append('.stat-card .sub{font-size:12px;color:#6e7681;margin-top:4px}')
lines.append('.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px;padding:8px 40px 24px}')
lines.append('.card{background:#161b22;border:1px solid #21262d;border-radius:12px;padding:24px}')
lines.append('.card h3{font-size:14px;font-weight:600;color:#c9d1d9;margin-bottom:16px;text-transform:uppercase;letter-spacing:.5px}')
lines.append('.full-width{grid-column:1/-1}')
lines.append('.chart-container{position:relative;width:100%}')
lines.append('.chart-container.bar{height:340px}')
lines.append('.chart-container.pie{height:360px}')
lines.append('.chart-container.line{height:300px}')
lines.append('#map{height:440px;border-radius:8px}')
lines.append('.legend-row{display:flex;gap:16px;margin-top:12px;flex-wrap:wrap}')
lines.append('.legend-item{display:flex;align-items:center;gap:6px;font-size:12px;color:#8b949e}')
lines.append('.legend-dot{width:10px;height:10px;border-radius:50%}')
lines.append('</style>')
lines.append('</head>')
lines.append('<body>')

# Header
lines.append('<div class="header">')
lines.append('<h1>LA County Industrial and Warehouse Parcels</h1>')
lines.append('<p>Assessor data 2006-2021 | Buildings &ge; 50,000 SF | 68,218 filtered parcels</p>')
lines.append('</div>')

# Stats
lines.append('<div class="stats-row">')
for label, value, sub in [
    ('Total Parcels', '68,218', 'Across 16 roll years'),
    ('Avg Building Size', '121,296', 'Square feet'),
    ('Median Building Size', '87,512', 'Square feet'),
    ('Largest Building', '2,468,000', 'Square feet'),
]:
    lines.append(f'<div class="stat-card"><div class="label">{label}</div><div class="value">{value}</div><div class="sub">{sub}</div></div>')
lines.append('</div>')

# Charts grid
lines.append('<div class="grid">')
lines.append('<div class="card"><h3>Parcels by Use Type</h3><div class="chart-container bar"><canvas id="useChart"></canvas></div></div>')
lines.append('<div class="card"><h3>Building Size Distribution</h3><div class="chart-container pie"><canvas id="sqftChart"></canvas></div></div>')
lines.append('<div class="card"><h3>Inventory Trend by Year (Top 5 Categories)</h3><div class="chart-container line"><canvas id="trendChart"></canvas></div></div>')
lines.append('<div class="card"><h3>Top 20 Cities by Parcel Count</h3><div class="chart-container bar"><canvas id="cityChart"></canvas></div></div>')

# Map card
lines.append('<div class="card full-width"><h3>Geographic Distribution (2021 Roll Year)</h3><div id="map"></div>')
lines.append('<div class="legend-row">')
for color, label in [('#ff6b6b','Warehousing'),('#4ecdc4','Light Mfg'),('#ffe66d','Heavy Mfg'),('#a29bfe','Food Processing'),('#fd79a8','Other Industrial')]:
    lines.append(f'<div class="legend-item"><div class="legend-dot" style="background:{color}"></div> {label}</div>')
lines.append('</div></div>')
lines.append('</div>')

# JavaScript
lines.append('<script>')
lines.append('var ll=' + ll_json + ';')
lines.append('Chart.defaults.color="#8b949e";Chart.defaults.borderColor="#21262d";')

# Use type bar chart
lines.append('var palette=["#58a6ff","#3fb950","#d29922","#f78166","#bc8cff","#ff7b72","#79c0ff","#7ee787","#e3b341","#ffa198"];')
lines.append('var useLabels=["Warehousing/Distrib/Storage","Light Manufacturing","Heavy Manufacturing","Food Processing Plant","Industrial","Motion Picture/Radio/TV","Mineral Processing","Open Storage","Parking Lot (Industrial)","Lumber Yard"];')
lines.append('var useValues=[39304,18270,6468,1853,708,689,341,297,246,42];')
lines.append('new Chart(document.getElementById("useChart"),{type:"bar",data:{labels:useLabels,datasets:[{data:useValues,backgroundColor:palette,borderRadius:6,barThickness:22}]},options:{indexAxis:"y",responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{grid:{color:"#21262d"},ticks:{callback:function(v){return v>=1000?(v/1000)+"k":v}}},y:{grid:{display:false}}}}});')

# Sqft doughnut
lines.append('new Chart(document.getElementById("sqftChart"),{type:"doughnut",data:{labels:["50k-100k","100k-200k","200k-500k","500k-1M","1M+"],datasets:[{data:[40152,19866,7156,886,158],backgroundColor:["#58a6ff","#3fb950","#d29922","#f78166","#bc8cff"],borderColor:"#161b22",borderWidth:3}]},options:{responsive:true,maintainAspectRatio:false,cutout:"55%",plugins:{legend:{position:"right",labels:{padding:14,usePointStyle:true,pointStyle:"circle"}}}}});')

# Trend line chart
lines.append('var yrs=["2006","2007","2008","2009","2010","2011","2012","2013","2014","2015","2016","2017","2018","2019","2020","2021"];')
lines.append('var td={"Warehousing":[2318,2335,2349,2388,2411,2422,2439,2457,2469,2479,2498,2494,2536,2560,2567,2582],"Light Mfg":[1177,1170,1165,1158,1159,1151,1155,1139,1144,1135,1126,1125,1114,1114,1118,1120],"Heavy Mfg":[456,439,432,425,422,414,405,400,399,394,391,382,381,379,374,375],"Food Proc":[109,109,110,113,114,113,117,114,115,115,118,119,119,122,124,122],"Industrial":[32,37,41,39,39,42,43,43,46,46,44,44,51,53,54,54]};')
lines.append('var tclr=["#58a6ff","#3fb950","#d29922","#f78166","#bc8cff"];')
lines.append('new Chart(document.getElementById("trendChart"),{type:"line",data:{labels:yrs,datasets:Object.keys(td).map(function(k,i){return{label:k,data:td[k],borderColor:tclr[i],backgroundColor:tclr[i]+"22",fill:true,tension:0.3,pointRadius:3,borderWidth:2}})},options:{responsive:true,maintainAspectRatio:false,interaction:{mode:"index",intersect:false},plugins:{legend:{position:"bottom",labels:{usePointStyle:true,pointStyle:"circle",padding:12,font:{size:11}}}},scales:{x:{grid:{color:"#21262d"}},y:{grid:{color:"#21262d"}}}}});')

# City bar chart
lines.append('var cl=["LOS ANGELES","VERNON","CARSON","SANTA FE SPRINGS","INDUSTRY","COMPTON","COMMERCE","CITY OF INDUSTRY","TORRANCE","CERRITOS","GARDENA","POMONA","LA MIRADA","LONG BEACH","SANTA CLARITA","(blank)","IRWINDALE","PICO RIVERA","MONTEBELLO","SOUTH GATE"];')
lines.append('var cv=[15542,4235,4222,3940,3421,3167,2862,2141,1633,1411,1402,1375,1223,1109,1093,1000,903,766,753,729];')
lines.append('new Chart(document.getElementById("cityChart"),{type:"bar",data:{labels:cl,datasets:[{data:cv,backgroundColor:"#58a6ff88",borderColor:"#58a6ff",borderWidth:1,borderRadius:4,barThickness:16}]},options:{indexAxis:"y",responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{grid:{color:"#21262d"},ticks:{callback:function(v){return v>=1000?(v/1000)+"k":v}}},y:{grid:{display:false},ticks:{font:{size:11}}}}}});')

# Leaflet map
lines.append('var map=L.map("map",{scrollWheelZoom:true}).setView([33.97,-118.18],10);')
lines.append('L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",{attribution:"CARTO",maxZoom:18}).addTo(map);')
lines.append('var cm={"Ware":"#ff6b6b","Ligh":"#4ecdc4","Heav":"#ffe66d","Food":"#a29bfe"};')
lines.append('ll.forEach(function(p){var c=cm[p[3]]||"#fd79a8";L.circleMarker([p[0],p[1]],{radius:Math.min(3+p[2]/100000,10),fillColor:c,color:c,weight:0.5,fillOpacity:0.65}).addTo(map).bindPopup("<b>"+p[3]+"</b><br>"+p[2].toLocaleString()+" SF");});')

lines.append('</script>')
lines.append('</body>')
lines.append('</html>')

html = '\n'.join(lines)

with open(r"C:\Users\albea\Downloads\LA_County_Industrial_Dashboard.html", "w", encoding="utf-8") as f:
    f.write(html)

print(f"Dashboard saved! Size: {len(html):,} bytes")
