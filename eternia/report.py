"""Create a portable, offline HTML world-history explorer (no dependencies)."""


def make_society_html(data):
    """Inspect paid output, explicit voluntary purposes and escrow in history."""
    html = make_physical_html(data)
    html = html.replace('v0.6.1', 'v0.7').replace('The Physical World', 'The Living Economy')
    html = html.replace('Caravans cross rivers, roads, and mountain passes. Follow cargo, travelers, infrastructure, and the cost of distance.',
                        'Follow local prices, funded jobs, who travels to take them, who gets paid, and goods that follow the price.')
    panel = """<section class="panel" id="economyPanel"><p class="eyebrow">Economic agency and public authority</p>
<h2>Work, compensation, and voluntary purpose</h2>
<p class="hint">Councils need a local majority and prior-cycle votes to spend town money; organizations vote to spend
their own holdings; individuals hire with their own coins. Every employer escrows the full wages first, and open jobs
are visible in neighboring towns. Public-road maintenance does not grant private ownership.</p>
<div class="stats" id="economicStats"></div><p class="hint" id="runProvenance"></p>
<div class="two equal"><div><h3>Funded jobs in this town</h3><div class="scroll" id="workOrders" style="max-height:440px;overflow-y:auto"></div></div>
<div><h3>Recorded work and compensation</h3><p class="hint">Personal production creates owned inventory. Voluntary action carries a purpose.
A paid alternative is a planning-time quote; competing workers may claim it first.</p><div class="scroll" id="workHistory" style="max-height:360px;overflow-y:auto"></div></div></div></section>"""
    panel += """<section class="panel" id="marketPanel" style="margin-top:24px"><p class="eyebrow">Local markets</p>
<h2>Prices, purchases and shipments</h2>
<p class="hint">Each town posts prices from its own supply and demand: stored, accessible and incoming goods plus last year's
production, compared with expected use and a customary reserve. Coverage above 1 lowers the price; below 1 raises it, by at
most 25% per cycle. Markets sell at the posted price and buy at 80% of it. Merchants consign goods to a neighboring market
that escrows payment at its buying price; they are paid only if the caravan arrives.</p>
<div class="stats" id="marketStats"></div>
<div class="two equal"><div><h3>Posted prices (coins per unit)</h3><div id="priceTable"></div>
<div class="row"><h3>Price history</h3><label>Good <select id="priceGood" aria-label="Choose a good">
<option value="food">Food</option><option value="wood">Wood</option><option value="iron">Iron</option></select></label></div>
<svg id="priceChart" viewBox="0 0 600 210" style="width:100%;height:210px" role="img" aria-label="Posted price per town over time"></svg>
<p class="hint" id="priceLegend"></p></div>
<div><h3>Market activity involving this town</h3><div class="scroll" id="marketTrades" style="max-height:520px;overflow-y:auto"></div></div></div></section>"""
    panel += """<section class="panel" id="ambitionPanel" style="margin-top:24px"><p class="eyebrow">Ambitions</p>
<h2>What people want, and why it changes</h2>
<p class="hint">Six motives (security, wealth, belonging, curiosity, influence, legacy) move slowly with experience and drift
back toward each person's temperament. A goal is held for at least two years; it changes only when another ambition
clearly scores higher, or after it is reached, when a person may aim higher, move on, or take on nothing new.
Every change below records its reason and the experiences behind it.</p>
<div class="two equal"><div><h3>People in this town now</h3><div class="scroll" id="ambitionPeople" style="max-height:560px;overflow-y:auto"></div></div>
<div><h3>Goal history in this town</h3><div class="scroll" id="ambitionLog" style="max-height:560px;overflow-y:auto"></div></div></div></section>"""
    panel += """<section class="panel" id="inequalityPanel" style="margin-top:24px"><p class="eyebrow">Inequality and its consequences</p>
<h2>Who holds what, and how people respond</h2>
<p class="hint">Measured over the named people only. Wealth is coins, goods at the home market's buying price, and
structures at the cost of their materials. The Gini coefficient is 0 when everyone holds the same. Fairness is each
person's own belief about how the local economy treats them (0.5 neutral), built only from what they experienced.
People never see anyone else's wealth.</p>
<div class="stats" id="inequalityStats"></div>
<div class="two equal"><div><div class="row"><h3>Wealth inequality over time</h3><label>Measure <select id="inequalityMeasure" aria-label="Choose an inequality measure">
<option value="wealth_gini">Wealth Gini</option><option value="income_gini">Income Gini (past year)</option><option value="poverty_share">Poverty share</option>
<option value="food_insecure_share">Food insecure share</option><option value="poorest_third_mean">Poorest third, mean wealth</option></select></label></div>
<svg id="inequalityChart" viewBox="0 0 600 210" style="width:100%;height:210px" role="img" aria-label="Inequality measure over time"></svg>
<p class="hint" id="inequalityLegend"></p></div>
<div><h3>Wealth in this town</h3><div class="scroll" id="wealthBars" style="max-height:420px;overflow-y:auto"></div></div></div></section>"""
    marker = '<section class="panel" style="margin-top:24px" aria-label="Physical geography and logistics">'
    html = html.replace(marker, panel + marker, 1)
    # The regional generator owns the clock, data and selected-town controls.
    script = r"""<script>
function employerLabel(o){const e=o.employer||{kind:'municipal'};
 if(e.kind==='person'){const p=(snaps[+slider.value].agents||[]).find(a=>a.id===e.id);return 'Private employer '+esc(p?p.name:'person #'+e.id);}
 if(e.kind==='institution')return 'Organization '+fmt(e.id)+' · Mandate '+fmt(o.proposal);
 return 'Council '+fmt(o.institution)+(o.proposal===null||o.proposal===undefined?' · Posted before observation':' · Mandate '+fmt(o.proposal));}
function renderEconomy(){
 const snap=snaps[+slider.value],town=+byId('townFilter').value,m=snap.economic_metrics||{};
 const orders=(snap.work_orders||[]).filter(o=>o.settlement===town);
 const escrow=(snap.work_orders||[]).reduce((total,o)=>total+n(o.escrow),0);
 byId('economicStats').innerHTML=[['Regional wages paid',m.wages_paid],['Wages still escrowed',escrow],['Private hires posted',m.private_orders],['Organization commissions',m.commissions],['Voluntary actions',m.volunteer_actions],['Voluntary choices with paid quote',m.voluntary_with_paid_option]].map(([label,value])=>'<div><small>'+esc(label)+'</small><strong class="value">'+fmt(value)+'</strong></div>').join('');
 const source=data.provenance||{};
 byId('runProvenance').textContent='Seed '+data.seed+' · '+data.ticks_per_year+' cycles/year · Policy '+(source.policy_style||'balanced')+' · Source '+String(source.source_fingerprint||'').slice(0,12)+(source.source_worktree_dirty?' (working tree)':'');
 byId('workOrders').innerHTML=orders.slice(-12).reverse().map(o=>'<article class="entry"><strong>Order '+fmt(o.id)+' · '+esc(o.resource)+' · '+esc(o.status)+'</strong><p>'+fmt(o.unit_wage)+' coins / unit · '+fmt(o.remaining)+' units remaining · '+fmt(o.escrow)+' coins escrowed</p><p class="hint">'+employerLabel(o)+' · Available after tick '+fmt(o.created)+' · Expires '+fmt(o.expires)+'</p></article>').join('')||'<p class="hint">No job has been funded here at this snapshot.</p>';
 const records=(data.work_history||[]).slice(0,snap.work_history_count||0).filter(w=>w.settlement===town).slice(-22).reverse();
 const people=Object.fromEntries((snap.agents||[]).map(a=>[a.id,a.name]));
 const labels={municipal_output:'Paid municipal output',institution_commission:'Paid organization commission',private_employment:'Paid private employment',personal_goods_sale:'Personal goods sold',peer_goods_sale:'Goods sold to another person',personal_inventory:'Personal supplies',voluntary_shared_reserves:'Voluntary shared reserves',voluntary_project:'Voluntary project preparation',voluntary_construction_aid:'Voluntary construction aid',voluntary_knowledge_sharing:'Voluntary teaching',personal_property:'Personal property',personal_knowledge:'Personal learning',voluntary_public_transport:'Voluntary public transport'};
 byId('workHistory').innerHTML=records.map(w=>{const purpose=typeof w.purpose==='string'?w.purpose:w.purpose.kind;return '<article class="entry"><time>Tick '+fmt(w.tick)+' · '+esc(people[w.actor]||'Person #'+w.actor)+' · '+esc(w.action)+'</time><p><strong>'+esc(labels[purpose]||purpose)+'</strong></p><p>'+fmt(w.coins)+' coins received'+(w.resource?' · '+fmt(w.amount)+' '+esc(w.resource):'')+(w.order!==undefined?' · Public order '+fmt(w.order):'')+'</p>'+(w.donated_resource?'<p class="hint">Voluntary transfer: '+fmt(w.donated_amount)+' '+esc(w.donated_resource)+'</p>':'')+(w.paid_alternative_quote?'<p class="hint">Available paid quote when planning: '+fmt(w.paid_alternative_quote)+' coins; not guaranteed.</p>':'')+'</article>';}).join('')||'<p class="hint">Advance time to inspect recorded work.</p>';
}
slider.addEventListener('input',renderEconomy);byId('townFilter').addEventListener('change',renderEconomy);renderEconomy();
function renderMarket(){
 const snap=snaps[+slider.value],market=snap.market||{},m=market.metrics||{},town=+byId('townFilter').value;
 const towns=snap.settlements||[],goods=['food','wood','iron'],palette=['#e1bd7d','#91b5df','#88cbb4','#d29bd2'];
 const rule=(data.market||{}).rule||{},share=n(rule.bid_share||.8),base=rule.base_prices||{};
 byId('marketStats').innerHTML=[['Market purchases',m.purchases],['Market sales',m.sales],['Consignments sent',m.consignments],['Consignments delivered',m.consignments_delivered],['Lost on the road',m.consignments_lost],['Merchant gain (coins)',m.consignment_gain]].map(([label,value])=>'<div><small>'+esc(label)+'</small><strong class="value">'+fmt(value)+'</strong></div>').join('');
 const prices=market.prices||{},cover=market.coverage||{};
 byId('priceTable').innerHTML='<table style="width:100%;border-collapse:collapse"><tr><th style="text-align:left">Town</th>'+goods.map(g=>'<th style="text-align:left">'+esc(g)+' (base '+fmt(base[g])+')</th>').join('')+'</tr>'+towns.map(t=>{const p=prices[t.id]||{},c=cover[t.id]||{};return '<tr'+(t.id===town?' style="color:var(--mint)"':'')+'><td>'+esc(t.name)+'</td>'+goods.map(g=>'<td>'+fmt(p[g])+' <span class="hint">buys '+fmt(Math.round(n(p[g])*share*100)/100)+' · cover '+fmt(c[g])+'</span></td>').join('')+'</tr>';}).join('')+'</table>';
 const good=byId('priceGood').value,history=((data.market||{}).history||[]).filter(h=>h.tick<=n(snap.tick));
 const values=history.flatMap(h=>towns.map(t=>n((h.prices[t.id]||{})[good]))),top=Math.max(1,...values),last=Math.max(1,...history.map(h=>h.tick));
 let svg='<rect width="600" height="210" fill="#0a1b22" rx="10"/>';
 towns.forEach((t,i)=>{const pts=history.map(h=>(30+h.tick/last*550).toFixed(1)+','+(190-n((h.prices[t.id]||{})[good])/top*165).toFixed(1)).join(' ');svg+='<polyline points="'+pts+'" fill="none" stroke="'+palette[i%palette.length]+'" stroke-width="'+(t.id===town?3:1.5)+'"/>';});
 svg+='<text x="34" y="20" fill="#a8bdbb" font-size="11">'+fmt(top)+' coins</text><text x="30" y="205" fill="#a8bdbb" font-size="11">tick 0</text><text x="540" y="205" fill="#a8bdbb" font-size="11">tick '+fmt(last)+'</text>';
 byId('priceChart').innerHTML=svg;
 byId('priceLegend').innerHTML=towns.map((t,i)=>'<span style="color:'+palette[i%palette.length]+'">■ '+esc(t.name)+'</span>').join(' · ')+' · posted '+esc(good)+' price each cycle';
 const people=Object.fromEntries((snap.agents||[]).map(a=>[a.id,a.name])),name=id=>(towns.find(t=>t.id===id)||{}).name||'town '+id;
 const labels={purchase:'Bought from the market',sale:'Sold to the market',consignment:'Consigned to another market',delivery:'Consignment delivered and paid',loss:'Consignment lost on the road'};
 const records=(data.trade_history||[]).slice(0,snap.trade_history_count||0).filter(r=>r.settlement===town||r.origin===town).slice(-24).reverse();
 byId('marketTrades').innerHTML=records.map(r=>'<article class="entry"><time>Tick '+fmt(r.tick)+' · '+esc(people[r.actor]||'Person #'+r.actor)+'</time><p><strong>'+esc(labels[r.kind]||r.kind)+'</strong></p><p>'+fmt(r.amount)+' '+esc(r.resource)+' at '+fmt(r.unit_price)+' coins each'+(r.origin!==undefined?' · '+esc(name(r.origin))+' → '+esc(name(r.settlement)):'')+'</p>'+(r.expected_gain!==undefined?'<p class="hint">Expected gain at departure '+fmt(r.expected_gain)+' coins after risk and provisions.</p>':'')+(r.gain!==undefined?'<p class="hint">Gain against the goods\' value at home: '+fmt(r.gain)+' coins'+(r.reason?' · '+esc(r.reason):'')+'</p>':'')+'</article>').join('')||'<p class="hint">No market activity involving this town by this snapshot.</p>';
}
slider.addEventListener('input',renderMarket);byId('townFilter').addEventListener('change',renderMarket);byId('priceGood').addEventListener('change',renderMarket);renderMarket();
function describeGoal(g){g=g||{};const t=fmt(g.target);return ({wealth:'Hold '+t+' coins',profit:'Hold '+t+' coins from trade',food:'Keep a reserve of '+t+' food',houses:'Own '+t+' house'+(n(g.target)===1?'':'s'),knowledge:'Reach Aether knowledge level '+t,influence:'Carry out '+t+' public decisions'})[g.kind]||String(g.kind||'No goal');}
function renderAmbitions(){
 const snap=snaps[+slider.value],town=+byId('townFilter').value,minds=snap.minds||{};
 const motives=['security','wealth','belonging','curiosity','influence','legacy'];
 const people=(snap.agents||[]).filter(a=>a.home===town);
 byId('ambitionPeople').innerHTML=people.map(a=>{const m=minds[a.id]||{},mot=m.motivations||{},temp=m.temperament||{};const done=m.completed_tick!==null&&m.completed_tick!==undefined;
  return '<article class="entry"><strong>'+esc(a.name)+'</strong> <span class="badge">'+esc(a.role)+'</span><p>'+esc(describeGoal(a.goal))+'</p><p class="hint">Held since cycle '+fmt(m.goal_since)+' · '+esc(m.goal_origin||'')+(done?' · reached at cycle '+fmt(m.completed_tick):'')+(m.content_since!==null&&m.content_since!==undefined?' · content, took on nothing new':'')+'</p>'+motives.map(k=>'<div class="hint" style="display:flex;gap:8px;align-items:center"><span style="width:72px">'+k+'</span><progress value="'+n(mot[k])+'" max="1" style="flex:1" aria-label="'+k+'"></progress><span style="width:92px">'+fmt(Math.round(n(mot[k])*100)/100)+' (temperament '+fmt(Math.round(n(temp[k])*100)/100)+')</span></div>').join('')+'</article>';}).join('')||'<p class="hint">Nobody lives here at this snapshot.</p>';
 const labels={completed:'Reached a goal',escalated:'Aimed higher',revised:'Changed goal',content:'Took on nothing new',inherited:'Inherited a goal',ended:'Died before reaching a goal'};
 const log=(data.goal_log||[]).slice(0,snap.goal_log_count||0).filter(e=>e.settlement===town&&e.event!=='assigned').slice(-30).reverse();
 byId('ambitionLog').innerHTML=log.map(e=>'<article class="entry"><time>Cycle '+fmt(e.tick)+' · '+esc(e.name||'')+'</time><p><strong>'+esc(labels[e.event]||e.event)+'.</strong> '+esc(e.reason||'')+'</p>'+((e.evidence||[]).length?'<p class="hint">Evidence: '+esc(e.evidence.join(' · '))+'</p>':'')+'</article>').join('')||'<p class="hint">No goal has been reached or changed here by this snapshot.</p>';
}
slider.addEventListener('input',renderAmbitions);byId('townFilter').addEventListener('change',renderAmbitions);renderAmbitions();
function renderInequality(){
 const snap=snaps[+slider.value],town=+byId('townFilter').value,q=snap.inequality;
 if(!q){byId('inequalityStats').innerHTML='<p class="hint">No inequality record in this history.</p>';return;}
 const local=(q.towns||{})[town]||{},region=q.region||{},minds=snap.minds||{};
 const residents=(snap.agents||[]).filter(a=>a.home===town),fair=residents.map(a=>n((minds[a.id]||{}).fairness??.5));
 const levies=(data.events||[]).filter(e=>e.kind==='levy'&&e.year===snap.year).reduce((t,e)=>t+n(e.amount),0);
 byId('inequalityStats').innerHTML=[['Wealth Gini, this town',local.wealth_gini],['Wealth Gini, region',region.wealth_gini],['Poverty share, this town',local.poverty_share],['Food insecure, this town',local.food_insecure_share],['Mean fairness, this town',fair.length?fair.reduce((a,b)=>a+b,0)/fair.length:0.5],['Levies paid this year',levies]].map(([label,value])=>'<div><small>'+esc(label)+'</small><strong class="value">'+fmt(Math.round(n(value)*100)/100)+'</strong></div>').join('');
 const key=byId('inequalityMeasure').value,towns=snap.settlements||[],palette=['#e1bd7d','#91b5df','#88cbb4','#d29bd2'];
 const history=snaps.filter(s=>s.inequality&&s.year<=snap.year),last=Math.max(1,...history.map(s=>s.year));
 const series=[['Region',s=>n((s.inequality.region||{})[key]),'#e8eeea']].concat(towns.map((t,i)=>[t.name,s=>n(((s.inequality.towns||{})[t.id]||{})[key]),palette[i%palette.length]]));
 const top=Math.max(key.endsWith('mean')?1:.01,...history.flatMap(s=>series.map(([,get])=>get(s))));
 let svg='<rect width="600" height="210" fill="#0a1b22" rx="10"/>';
 series.forEach(([label,get,color],i)=>{const pts=history.map(s=>(30+s.year/last*550).toFixed(1)+','+(190-get(s)/top*165).toFixed(1)).join(' ');svg+='<polyline points="'+pts+'" fill="none" stroke="'+color+'" stroke-width="'+(i===0?3:1.5)+'"'+(i===0?' stroke-dasharray="6 4"':'')+'/>';});
 svg+='<text x="34" y="20" fill="#a8bdbb" font-size="11">'+fmt(Math.round(top*100)/100)+'</text><text x="30" y="205" fill="#a8bdbb" font-size="11">year 0</text><text x="535" y="205" fill="#a8bdbb" font-size="11">year '+fmt(last)+'</text>';
 byId('inequalityChart').innerHTML=svg;
 byId('inequalityLegend').innerHTML=series.map(([label,,color])=>'<span style="color:'+color+'">■ '+esc(label)+'</span>').join(' · ');
 const people=(q.people||[]).filter(p=>p.home===town).sort((a,b)=>n(b.wealth)-n(a.wealth)),richest=Math.max(1,...people.map(p=>n(p.wealth)));
 byId('wealthBars').innerHTML=people.map(p=>{const m=Object.values(minds).length?(minds[p.id]||{}):{};return '<div class="hint" style="display:flex;gap:8px;align-items:center;margin:6px 0"><span style="width:150px">'+esc(p.lineage)+' <span class="badge">'+esc(p.role)+'</span></span><progress value="'+n(p.wealth)+'" max="'+richest+'" style="flex:1" aria-label="'+esc(p.lineage)+' wealth"></progress><span style="width:170px">'+fmt(Math.round(n(p.wealth)))+' wealth · '+fmt(Math.round(n(p.income)))+' income · fairness '+fmt(Math.round(n(m.fairness??.5)*100)/100)+'</span></div>';}).join('')||'<p class="hint">Nobody lives here at this snapshot.</p>';
}
slider.addEventListener('input',renderInequality);byId('townFilter').addEventListener('change',renderInequality);byId('inequalityMeasure').addEventListener('change',renderInequality);renderInequality();
</script>"""
    return html.replace('</body></html>', script + '</body></html>')


def make_evaluation_html(data):
    """Render recorded seed/scenario comparisons, including unsuccessful goals."""
    rows = []
    for case in data['cases']:
        s = case['summary']
        values = [s['seed'], s['scenario'], s['policy_style'], s['goals_completed'],
                  round(s['mean_goal_fraction'], 3), round(s['wages_paid'], 2),
                  s['volunteer_actions'], s['voluntary_with_paid_option'],
                  round(s['hunger_rate'] * 100, 2), s['road_repairs'], s['private_orders'],
                  s['labor_migrations'], round(s['wages_after_migration'], 2),
                  s.get('retail_purchases', 0), s.get('consignments', 0), s.get('contract_shipments', 0),
                  s.get('negative_expected_departures', 0), s.get('losing_shipments', 0),
                  round(s.get('food_imported_by_highfen', 0), 2), s.get('goal_completions', 0),
                  s.get('goal_revisions', 0), s.get('goals_abandoned', 0), s.get('wealth_gini', 0),
                  s.get('mean_fairness', .5), s.get('cooperative_share', 0), round(s.get('levies_paid', 0), 2)]
        rows.append('<tr data-scenario="' + escape(s['scenario'], quote=True) +
                    '" data-policy="' + escape(s['policy_style'], quote=True) + '">' +
                    ''.join('<td>' + escape(str(value)) + '</td>' for value in values) + '</tr>')
    headers = ['Seed', 'Scenario', 'Policy', 'Goals met / 18', 'Mean goal fraction',
               'Wages (coins)', 'Voluntary actions', 'With paid quote', 'Hunger cycles (%)', 'Road repairs',
               'Private hires', 'Moves then paid', 'Wages after moving', 'Market purchases',
               'Consignments', 'Contract caravans', 'Left expecting a loss', 'Losing shipments', 'Food into Highfen',
               'Goals reached (lifetime)', 'Goal changes', 'Goals abandoned', 'Wealth Gini', 'Mean fairness',
               'In cooperatives', 'Levies paid']
    options = lambda values: ''.join('<option>' + escape(value) + '</option>' for value in values)
    definitions = ''.join('<p><strong>' + escape(key) + ':</strong> ' + escape(value) + '</p>'
                          for key, value in data['definitions'].items())
    groups = ''.join('<li>' + escape(g['scenario'] + ' / ' + g['policy_style']) +
                     ': mean goals met ' + str(round(g['means']['goals_completed'], 2)) +
                     ', observed range ' + escape(str(g['ranges']['goals_completed'])) +
                     '; mean wages ' + str(round(g['means']['wages_paid'], 2)) + ' coins; mean moves followed by paid work ' +
                     str(round(g['means']['labor_migrations'], 2)) + '; mean food delivered to Highfen ' +
                     str(round(g['means'].get('food_imported_by_highfen', 0), 2)) + ' units.</li>'
                     for g in data['groups'])
    limitations = ''.join('<li>' + escape(text) + '</li>' for text in data['limitations'])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Eternia v0.7 · Behavioral evaluation</title><style>
:root{{color-scheme:dark;font-family:system-ui,sans-serif;background:#0a151c;color:#e8eeea}}body{{margin:0}}main{{max-width:1200px;margin:auto;padding:36px 22px}}h1{{font-size:32px}}p,li{{line-height:1.6;color:#b8c9c6}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;margin:20px 0}}th,td{{text-align:left;padding:12px;border-bottom:1px solid #29434a;white-space:nowrap}}select{{padding:8px;margin:8px 14px 8px 0}}a{{color:#88cbb4}}
</style></head><body><main><p>Eternia v0.7 · The Living Economy</p>
<h1>Do people achieve their goals?</h1><p>{len(data['cases'])} runs · {data['years']} years per run · Seeds {escape(', '.join(map(str,data['seeds'])))}
· Identical authoritative rules; different initial scenarios and programmed priorities.</p>
<label>Scenario <select id="scenario"><option value="">All scenarios</option>{options(data['scenarios'])}</select></label>
<label>Policy <select id="policy"><option value="">All policies</option>{options(data['policy_styles'])}</select></label>
<div class="scroll"><table><thead><tr>{''.join('<th>'+escape(h)+'</th>' for h in headers)}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<h2>Arithmetic means and observed ranges across seeds</h2><ul>{groups}</ul>
<h2>Metric definitions</h2>{definitions}<h2>Interpretation limits</h2><ul>{limitations}</ul>
<p><a href="evaluation.json">Download summaries, work evidence and run provenance</a></p></main><script>
function filterRows(){{const s=document.getElementById('scenario').value,p=document.getElementById('policy').value;document.querySelectorAll('tbody tr').forEach(row=>row.hidden=!!((s&&row.dataset.scenario!==s)||(p&&row.dataset.policy!==p)));}}
document.getElementById('scenario').addEventListener('change',filterRows);document.getElementById('policy').addEventListener('change',filterRows);
</script></body></html>"""

import json
from html import escape
from urllib.parse import quote


def make_html(data):
    if data.get('mode') == 'society':
        return make_society_html(data)
    if data.get('mode') == 'physical_world':
        return make_physical_html(data)
    if data.get('mode') == 'civilizations':
        return make_civilizations_html(data)
    if data.get('mode') in ('community', 'institutions'):
        return make_community_html(data)
    encoded = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    template = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Eternia — Historical Observatory</title>
<style>
:root {color-scheme:dark;--bg:#09131b;--panel:#10222d;--line:#2a4652;--text:#e4e9e7;--muted:#a5b9bb;--gold:#d8b877;--teal:#72c5b6}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 80% 0,#203a41 0,transparent 33%),var(--bg);color:var(--text);font:15px system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1200px;margin:auto;padding:38px 22px 90px}h1{font-size:42px;letter-spacing:-1.4px;margin:6px 0}h2{font-size:17px;margin:0 0 16px}
p{color:var(--muted);line-height:1.5}small,.overline{font-size:12px;letter-spacing:2px;text-transform:uppercase;color:var(--gold)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px;min-width:0}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:20px 0}.stat{font-size:30px;font-weight:750;margin-top:7px}
.content{display:grid;grid-template-columns:1.2fr .8fr;gap:14px;margin-top:14px}
svg{max-width:100%}#map{width:100%;height:auto;background:#122a30;border-radius:12px}circle.town{fill:#d9bc7b;stroke:#fff2cf;stroke-width:.65}circle.magic{fill:#92a8ff;stroke:#e0e5ff}
path.river{stroke:#478ea5;stroke-width:2.5;fill:none;opacity:.7}#timeline{width:100%;accent-color:var(--teal);margin:20px 0 4px}
#events{height:460px;overflow-y:auto}#events>article{border-bottom:1px solid var(--line);padding:12px 0}#events time{color:var(--gold);font-size:12px}#events p{margin:5px 0;color:var(--text);font-size:14px}
#chart{width:100%;height:200px}.legend{font-size:12px;fill:#a5b9bb}.hint{font-size:13px;margin:4px 0}
.npc-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:18px 0}.npc-stats b{display:block;font-size:24px;margin-top:5px}
#npc{margin:14px 0}#decisions{max-height:460px;overflow-y:auto}#decisions article{padding:14px 0;border-bottom:1px solid var(--line)}
#decisions p{margin:6px 0}#decisions time{color:var(--gold)}.badge{font-size:11px;border:1px solid var(--line);padding:3px 7px;border-radius:20px;margin-left:8px;color:var(--teal)}.rejected{color:#ffb1a6}
details{color:var(--muted);font-size:13px}details summary{cursor:pointer}progress{width:100%;accent-color:var(--teal)}
@media(max-width:800px){.cards{grid-template-columns:repeat(2,1fr)}.content{grid-template-columns:1fr}h1{font-size:34px}}
@media(max-width:600px){.npc-stats{grid-template-columns:repeat(2,1fr)}}
</style></head><body><main>
<div class="overline">Project Eternia · Society Engine v0.2</div>
<h1>Historical Observatory</h1>
<p id="intro">An actual run of the rule-based prototype. Move through time to see what its simulated settlements and populations did.</p>
<div class="panel"><div style="display:flex;justify-content:space-between;align-items:center;gap:16px"><h2 style="margin:0">Simulation timeline</h2><b id="year">Year 0</b></div>
<input type="range" id="timeline" min="0" step="1" aria-label="Historical year">
<div style="display:flex;justify-content:space-between;color:var(--muted);font-size:12px"><span id="startLabel">Year Zero</span><span id="maxYear"></span></div></div>
<div class="cards">
<div class="panel"><small>Population</small><div class="stat" id="population"></div></div>
<div class="panel"><small>Settlements</small><div class="stat" id="settlements"></div></div>
<div class="panel"><small>Aether techniques</small><div class="stat" id="magic"></div></div>
<div class="panel"><small>Active named agents</small><div class="stat" id="agents"></div></div>
</div>
<section class="panel" id="npc" hidden>
<div class="overline">One agent · World-validated actions</div>
<h2 style="margin-top:8px" id="npcTitle">Edrin's decisions</h2><p id="goal"></p>
<div class="npc-stats"><div><small>Personal coins</small><b id="coins"></b></div><div><small>House ownership</small><b id="houses"></b></div><div><small>Hunger / 100</small><b id="hunger"></b></div><div><small>Energy / 100</small><b id="energy"></b></div></div>
<progress id="wealthProgress" aria-label="Progress toward personal wealth goal"></progress>
<p class="hint" id="npcState"></p><h2 style="margin-top:22px">Decision journal</h2>
<p class="hint">Each entry shows the proposal, its reason, and the world's response. Move the timeline to inspect earlier decisions.</p>
<div id="decisions"></div></section>
<div class="content"><section class="panel"><h2>Known world map</h2>
<svg id="map" viewBox="0 0 500 440" role="img" aria-label="Map showing settlements and population sizes">
<defs><pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#31505a"/></pattern></defs>
<rect width="500" height="440" fill="url(#dots)"/><path d="M-10 112 Q80 80 175 140 T500 240" class="river"/>
<g id="towns"></g></svg><p class="hint">Circle size represents settlement population. Purple indicates a reproduced Aether technique. Hover to inspect.</p></section>
<section class="panel"><h2>Historical events</h2><div id="events"></div></section></div>
<section class="panel" style="margin-top:14px"><h2 id="chartTitle">Population through history</h2><svg id="chart" viewBox="0 0 900 200" preserveAspectRatio="none" role="img" aria-label="Population over time"></svg></section>
<p class="hint">The world seed fixes randomness. The prototype has no human-controlled players, no combat, no realistic map generation, and no autonomous software updates. Designed for extension.</p>
</main><script>
const data=__ETERNIA_DATA__;
const snaps=data.snapshots, slider=document.getElementById('timeline');
const unit=data.demo?'Turn':'Year';
slider.max=snaps.length-1; document.getElementById('maxYear').textContent=unit+' '+data.year;
slider.setAttribute('aria-label','Simulation '+unit.toLowerCase());
if(data.demo){
 document.getElementById('startLabel').textContent='Turn 0';
 document.getElementById('intro').textContent='One miner pursues house ownership and personal wealth. An offline goal-based planner chooses from current observations; the world checks every action. The annual society simulation is paused during this experiment. No LLM is connected.';
 document.getElementById('chartTitle').textContent='Personal wealth through decisions';
 document.getElementById('chart').setAttribute('aria-label','Personal coins over time');
}
const fmt=n=>n.toLocaleString('en-US');
const escapeHtml=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function render(i){
 const snap=snaps[i];
 document.getElementById('year').textContent=unit+' '+fmt(snap.year);
 document.getElementById('population').textContent=fmt(snap.population);
 document.getElementById('settlements').textContent=fmt(snap.settlements.length);
 document.getElementById('magic').textContent=fmt(snap.magic_discoveries);
 document.getElementById('agents').textContent=fmt(snap.named_agents);
 document.getElementById('towns').innerHTML=snap.settlements.map(s=>{
 const x=s.x*5,y=s.y*4.4,r=Math.min(16,Math.max(3,Math.sqrt(s.population)/2.7));
 const focal=snap.focal_agent&&snap.focal_agent.home===s.id;
 return `<g>${focal?`<circle cx="${x}" cy="${y}" r="${r+5}" fill="none" stroke="#72c5b6" stroke-width="2"><title>${escapeHtml(snap.focal_agent.name)} is here</title></circle>`:''}<circle class="town ${s.knowledge===2?'magic':''}" cx="${x}" cy="${y}" r="${r}"><title>${escapeHtml(s.name)} — ${fmt(s.population)} residents, knowledge level ${s.knowledge}, ${(s.buildings||{}).house||0} houses</title></circle>${s.population>=150?`<text x="${x+r+3}" y="${y-5}" fill="#e5ecea" font-size="9">${escapeHtml(s.name)}</text>`:''}</g>`
 }).join('');
 const events=data.events.filter(e=>e.year<=snap.year).slice(-18).reverse();
 document.getElementById('events').innerHTML=events.length?events.map(e=>`<article><time>${unit} ${fmt(e.year)} · ${escapeHtml(e.kind)}</time><p>${escapeHtml(e.message)}</p></article>`).join(''):'<p>No events yet</p>';
 renderNpc(snap);
 drawChart(i);
}
function renderNpc(snap){
 const agent=snap.focal_agent, panel=document.getElementById('npc');
 panel.hidden=!agent;
 if(!agent)return;
 const town=snap.settlements.find(s=>s.id===agent.home), inv=agent.inventory;
 document.getElementById('npcTitle').textContent=agent.name+"'s decisions";
 document.getElementById('goal').textContent=data.demo.goal;
 document.getElementById('coins').textContent=fmt(inv.coins)+' / '+fmt(agent.wealth_goal);
 document.getElementById('houses').textContent=fmt(agent.structures.house||0);
 document.getElementById('hunger').textContent=fmt(agent.hunger);
 document.getElementById('energy').textContent=fmt(agent.energy);
 const progress=document.getElementById('wealthProgress');progress.max=agent.wealth_goal;progress.value=inv.coins;
 document.getElementById('npcState').textContent='Currently in '+town.name+' · Food '+fmt(inv.food)+' · Wood '+fmt(inv.wood)+' · Iron '+fmt(inv.iron)+' · Skills: '+agent.skills.join(', ')+'. A house remains in the settlement where it was built.';
 const decisions=(data.decisions||[]).filter(d=>d.year<=snap.year).slice(-24).reverse();
 document.getElementById('decisions').innerHTML=decisions.length?decisions.map(d=>{
  const result=d.result,p=d.perception||{},proposal=d.proposal||{};
  const action=String(proposal.type||'invalid proposal').replaceAll('_',' ');
  const inputs=Object.entries(proposal.params||{}).map(([key,value])=>key+': '+String(value)).join(' · ');
  const seen=p.inventory||{},deposits=p.deposits||{};
  return `<article><time>${unit} ${fmt(d.year)} · ${escapeHtml(action)}</time><span class="badge ${result.success?'':'rejected'}">${result.success?'Accepted':'Rejected'}</span>
  <p>${escapeHtml(d.rationale||'')}</p><p class="hint">${escapeHtml(inputs)}</p><p>${escapeHtml(result.message)}</p>
  <details><summary>What ${escapeHtml(agent.name)} observed</summary><p>${escapeHtml(p.settlement||'')} · Hunger ${fmt(p.hunger||0)} · Energy ${fmt(p.energy||0)} · Coins ${fmt(seen.coins||0)}<br>Accessible deposits: food ${fmt(deposits.food||0)}, wood ${fmt(deposits.wood||0)}, iron ${fmt(deposits.iron||0)}</p></details></article>`
 }).join(''):'<p>No decisions yet. Advance the timeline to watch the agent act.</p>';
}
function drawChart(selected){
 const values=snaps.map(s=>data.demo?s.focal_agent.inventory.coins:s.population);
 const max=Math.max(...values),end=Math.max(1,data.year);
 const pts=values.map((value,i)=>[20+snaps[i].year*860/end,180-(value/Math.max(1,max))*154]);
 const poly=pts.map(p=>p.join(',')).join(' ');
 const sel=pts[selected];
 document.getElementById('chart').innerHTML=`<line x1="20" y1="180" x2="880" y2="180" stroke="#45616a"/>
 <polyline points="${poly}" stroke="#72c5b6" stroke-width="2.5" fill="none" vector-effect="non-scaling-stroke"/>
 <line x1="${sel[0]}" x2="${sel[0]}" y1="10" y2="182" stroke="#d8b877" stroke-dasharray="4 4"/>
 <circle cx="${sel[0]}" cy="${sel[1]}" r="5" fill="#d8b877"/>
 <text x="26" y="16" class="legend">Max ${fmt(max)}</text><text x="20" y="196" class="legend">${unit} 0</text>
 <text x="830" y="196" class="legend">${data.year}</text>`;
}
slider.addEventListener('input',()=>render(+slider.value));slider.value=data.demo?snaps.length-1:0;render(+slider.value);
</script></body></html>'''
    return template.replace('__ETERNIA_DATA__', encoded)


def make_civilizations_html(data):
    """Render recorded regional history and local detail without running agents."""
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    template = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Eternia v0.5 · Interconnected Civilizations</title>
<style>
:root{color-scheme:dark;--bg:#0a151c;--panel:#11262e;--line:#2c4951;--text:#e8eeea;--muted:#a8bdbb;--mint:#88cbb4;--gold:#e1bd7d;--red:#e49a8e;--blue:#91b5df}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 85% 0,#284b48 0,transparent 43%),var(--bg);color:var(--text);font:14px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}main{max-width:1430px;padding:36px 24px 70px;margin:auto}h1{font-size:clamp(34px,5vw,58px);letter-spacing:-2px;line-height:1.08;max-width:900px;margin:12px 0}h2{font-size:19px;margin:0 0 14px;letter-spacing:-.3px}h3{font-size:20px;margin:6px 0}p{color:var(--muted);margin:8px 0 16px}small,.eyebrow{text-transform:uppercase;font-size:10px;letter-spacing:1.5px;color:var(--gold)}.panel,.profile,.agent{background:var(--panel);border:1px solid var(--line);border-radius:15px;padding:20px;min-width:0}.row{display:flex;justify-content:space-between;align-items:center;gap:12px}.header{align-items:start}.stamp{white-space:nowrap;color:var(--mint);border:1px solid var(--line);border-radius:10px;padding:10px 14px}.hint{font-size:12px;color:var(--muted)}.stats{display:grid;grid-template-columns:repeat(6,1fr);gap:14px;margin:22px 0}.stats>div{border-left:2px solid var(--line);padding:7px 12px}.value{display:block;font-size:29px;font-weight:700;letter-spacing:-1px}.profiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.profile{border-top:3px solid var(--town)}.profile.selected{outline:1px solid var(--town)}.two{display:grid;grid-template-columns:1.3fr 1fr;gap:16px;margin-top:16px}.equal{grid-template-columns:1fr 1fr}.agents{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.agent{border-top:2px solid var(--town)}.inventory{display:grid;grid-template-columns:repeat(2,1fr);gap:5px 12px;font-size:12px;color:var(--muted);margin:12px 0}.inventory b{color:var(--text);font-weight:600}.badge{border:1px solid var(--line);border-radius:20px;padding:2px 8px;color:var(--muted);font-size:11px}.positive{color:var(--mint)}.negative{color:var(--red)}.section{margin:28px 0 12px}.scroll{max-height:400px;overflow:auto;scrollbar-color:var(--line) transparent}article.entry{border-bottom:1px solid var(--line);padding:12px 0}article.entry:last-child{border:0}article.entry p{margin:5px 0;color:var(--text);font-size:13px}time{color:var(--gold);font-size:11px}select,button{font:inherit;font-size:12px;color:var(--text);background:#0a1b22;border:1px solid var(--line);border-radius:8px;padding:7px 10px;max-width:240px}label{font-size:12px;color:var(--muted)}input[type=range]{width:100%;accent-color:var(--mint);margin:18px 0 5px}progress{width:100%;height:6px;accent-color:var(--mint);display:block;margin:7px 0}#map{width:100%;height:330px;display:block}#chart{width:100%;height:200px;display:block}svg text{font-family:inherit}details{font-size:12px;margin-top:10px;color:var(--muted)}summary{cursor:pointer;color:var(--mint)}pre{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.6;font-size:11px}.empty{padding:15px 0;color:var(--muted)}.institution{padding:16px 0;border-bottom:1px solid var(--line)}.footer{font-size:12px;max-width:1030px;margin-top:28px}.callout{border-left:2px solid var(--gold);padding:8px 12px;margin:10px 0}.profile p{font-size:12px;margin:8px 0}.legend{display:flex;gap:15px;flex-wrap:wrap}.legend span:before{content:'';display:inline-block;width:17px;height:3px;background:var(--color);margin:0 6px 3px 0}
@media(max-width:1050px){.stats{grid-template-columns:repeat(3,1fr)}.two{grid-template-columns:1fr}.agents{grid-template-columns:repeat(3,minmax(0,1fr))}.profile{padding:16px}}
@media(max-width:720px){main{padding:24px 15px 45px}.header{display:block}.stamp{display:inline-block;margin-top:8px}.profiles{grid-template-columns:1fr}.agents{grid-template-columns:repeat(2,minmax(0,1fr))}.row{flex-wrap:wrap}.panel{padding:16px}.value{font-size:25px}#map{height:270px}}
@media(max-width:440px){.agents{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}}
</style></head><body><main>
<header class="row header"><div><div class="eyebrow">Eternia / Society Engine v0.5</div><h1>The First Interconnected Civilizations</h1><p>Independent households and institutions build a shared regional history. Trade, refusal, migration, and isolation are outcomes to inspect.</p></div><div class="stamp" id="seed"></div></header>
<section class="panel" aria-label="Recorded regional timeline"><div class="row"><h2 style="margin:0">Regional history</h2><strong id="yearLabel"></strong></div><input type="range" id="timeline" min="0" step="1" aria-label="Select recorded year"><div class="row hint"><span>Year 0 · No institutions or agreements</span><span id="endLabel"></span></div></section>
<section class="stats" id="stats" aria-label="Regional measurements"></section>
<div class="row section"><h2 style="margin:0">Settlements and economic structure</h2><label>Inspect settlement <select id="townFilter" aria-label="Choose settlement"></select></label></div>
<section class="profiles" id="profiles" aria-label="Compare settlement economies"></section>
<div class="two"><section class="panel"><div class="row"><h2>Trade network</h2><span class="hint" id="isolation"></span></div><svg id="map" viewBox="0 0 800 330" role="img" aria-label="Settlements and inter-settlement resource flows"></svg><div class="hint legend"><span style="--color:var(--gold)">Food</span><span style="--color:var(--mint)">Wood</span><span style="--color:var(--blue)">Iron</span></div><p class="hint">Solid lines show recorded cumulative shipments; dashed lines show current routes without recorded flow. A route can exist without a successful delivery.</p></section>
<section class="panel"><h2>Political relationships and borders</h2><div id="diplomacy"></div><div class="scroll" id="routes"></div></section></div>
<div class="row section"><h2 style="margin:0" id="localTitle"></h2><span class="hint" id="localCount"></span></div><section class="agents" id="agents" aria-label="Living people in selected settlement"></section>
<div class="two equal"><section class="panel"><div class="row"><h2>Competing institutions</h2><span class="hint" id="institutionCount"></span></div><div class="scroll" id="institutions"></div></section>
<section class="panel"><h2>Negotiations and collective decisions</h2><div class="hint" id="negotiationTotals"></div><div class="scroll" id="negotiations"></div></section></div>
<div class="two equal"><section class="panel"><div class="row"><h2>Historical events</h2><label>Kind <select id="eventFilter" aria-label="Filter historical events"><option value="">All events</option></select></label></div><div class="scroll" id="events"></div></section>
<section class="panel"><div class="row"><h2>Individual decisions</h2><label>Person <select id="personFilter" aria-label="Choose a local person"></select></label></div><div class="scroll" id="decisions"></div></section></div>
<section class="panel" style="margin-top:16px"><div class="row"><h2>Selected settlement through time</h2><label>Measure <select id="chartMetric" aria-label="Choose historical measure"><option value="population">Population</option><option value="wealth">Recorded coin holdings</option><option value="imports">Imported resource units</option><option value="exports">Exported resource units</option><option value="migration">Net represented migration</option></select></label></div><svg id="chart" viewBox="0 0 1000 200" role="img" aria-label="Selected settlement history"></svg><p class="hint" id="chartHint"></p></section>
<p class="footer">This offline report is a historical observer's view. Individual policies receive their own observations, not the private inventories and memories shown here. Households, production, institutions, and diplomacy follow explicit rules; the run does not prove open-ended intelligence or guarantee cooperation. A configured mining shock, if present, is a controlled scenario.</p>
</main><script>
const data=__ETERNIA_DATA__,snaps=data.snapshots,byId=id=>document.getElementById(id),slider=byId('timeline');
const n=v=>Number.isFinite(Number(v))?Number(v):0,fmt=v=>n(v).toLocaleString('en-US',{maximumFractionDigits:2});
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const colors=['#e1bd7d','#91b5df','#88cbb4','#d29bd2'],resourceColors={food:'#e1bd7d',wood:'#88cbb4',iron:'#91b5df'};
const stock=v=>['food','wood','iron'].map(r=>r+' '+fmt((v||{})[r])).join(' · '),sum=v=>Object.values(v||{}).reduce((s,x)=>s+n(x),0);
let current=snaps.length-1,townId=n(snaps[0]?.settlements?.[0]?.id);
slider.max=Math.max(0,snaps.length-1);slider.value=current;byId('seed').textContent='Seed '+data.seed+' · '+fmt(data.ticks_per_year)+' cycles / year';byId('endLabel').textContent='Year '+fmt(data.year);
byId('townFilter').innerHTML=(snaps[0]?.settlements||[]).map(s=>`<option value="${n(s.id)}">${esc(s.name)}</option>`).join('');byId('townFilter').value=townId;
byId('eventFilter').innerHTML+=[...new Set((data.events||[]).map(e=>e.kind))].sort().map(k=>`<option value="${esc(k)}">${esc(k).replaceAll('_',' ')}</option>`).join('');
function profile(snap,id){const all=snap.regional_metrics?.per_settlement||{};return all[id]||all[String(id)]||{};}
function purposeLabel(p,institutions){const values=p.purposes;if(Array.isArray(values))return values.join(', ')||'No active organizations';if(values&&typeof values==='object')return Object.entries(values).map(([kind,count])=>kind+' '+fmt(count)).join(' · ')||'No active organizations';return [...new Set(institutions.map(i=>i.purpose||'cooperative'))].join(', ')||'No active organizations';}
function townName(snap,id){return (snap.settlements||[]).find(s=>String(s.id)===String(id))?.name||'Settlement '+id;}
function currentTown(snap){return (snap.settlements||[]).find(s=>s.id===townId)||snap.settlements[0];}
function render(){const snap=snaps[current],m=snap.metrics||{},regional=snap.regional_metrics||{},agents=snap.agents||[],town=currentTown(snap),local=agents.filter(a=>a.home===town.id);townId=town.id;byId('yearLabel').textContent='Year '+fmt(snap.year);byId('townFilter').value=townId;
const stats=[['Population',snap.population],['Active institutions',(snap.institutions||[]).filter(i=>i.active!==false).length],['Active routes',regional.active_routes??(snap.routes||[]).filter(r=>r.active!==false).length],['Agreements',m.negotiation_successes||0],['Failed negotiations',m.negotiations_failed||0],['Regional migrations',m.regional_migrations||0]];
byId('stats').innerHTML=stats.map(([label,value])=>`<div><small>${esc(label)}</small><strong class="value">${fmt(value)}</strong></div>`).join('');
byId('profiles').innerHTML=snap.settlements.map((s,i)=>{const p=profile(snap,s.id),inst=(snap.institutions||[]).filter(o=>o.settlement_id===s.id&&o.active!==false),pol=snap.settlement_policies?.[s.id]||{};return `<article class="profile ${s.id===townId?'selected':''}" style="--town:${colors[i%colors.length]}"><small>${esc(p.specialization||'No enacted specialization')}</small><h3>${esc(s.name)}</h3><div class="row"><strong>${fmt(s.population)} residents</strong><span class="badge">${fmt(p.named_agents??agents.filter(a=>a.home===s.id).length)} represented</span></div><p>Cumulative output: ${esc(stock(p.production))}<br>Imports: ${esc(stock(p.imports))}<br>Exports: ${esc(stock(p.exports))}</p><p>Recorded coin holdings ${fmt(p.wealth??s.treasury)} · Institutions ${fmt(inst.length)}<br>Migration in ${fmt(p.migration_in)} / out ${fmt(p.migration_out)}<br>Member levy ${fmt(n(pol.tax_rate)*100)}% · Food labor ${fmt(n(pol.communal_labor)*100)}% · Granaries ${fmt(s.buildings?.granary)}</p><div class="hint">${esc(purposeLabel(p,inst))}</div></article>`}).join('');
byId('localTitle').textContent=town.name+' · people and institutions';byId('localCount').textContent=local.length+' living represented people';
byId('agents').innerHTML=local.length?local.map(a=>{const inv=a.inventory||{},g=a.goal||{},gk=g.kind||'',progress=gk==='houses'?n(a.structures?.house):gk==='knowledge'?n(a.knowledge):gk==='food'?n(inv.food):gk==='influence'?n(a.influence):n(inv.coins),target=n(g.target||a.wealth_goal||60);return `<article class="agent" style="--town:${colors[snap.settlements.indexOf(town)%colors.length]}"><div class="row"><small>${esc(a.role)}</small><span class="badge">Generation ${fmt(a.generation)}</span></div><h3>${esc(a.name)}</h3><div class="hint">Age ${fmt(a.age)} · Preferred institution ${esc(a.preferred_purpose||'—')}</div><p class="hint">Goal: ${esc(g.kind||'personal objective')} ${fmt(g.target||target)}<progress value="${Math.max(0,progress)}" max="${Math.max(1,target)}" aria-label="${esc(a.name)} goal progress"></progress>${fmt(progress)} / ${fmt(target)}</p><div class="inventory">${['food','wood','iron','coins'].map(r=>`<span>${esc(r)} <b>${fmt(inv[r])}</b></span>`).join('')}</div><div class="hint">Hunger ${fmt(a.hunger)} · Energy ${fmt(a.energy)}<br>Influence ${fmt(a.influence)} · Openness ${fmt(a.openness)}</div><details><summary>Skills and remembered experience</summary><p class="hint">${esc((a.skills||[]).join(', '))}</p><pre>${esc(JSON.stringify((a.memory||[]).slice(-4),null,2))}</pre></details></article>`}).join(''):'<p class="empty">No represented person is currently resident here. The aggregate population can continue independently.</p>';
renderMap(snap);renderPolitics(snap);renderInstitutions(snap);renderNegotiations(snap);renderEvents(snap);renderDecisions(snap,local);drawChart();}
function renderMap(snap){const towns=snap.settlements||[],xs=towns.map(s=>n(s.x)),ys=towns.map(s=>n(s.y)),minX=Math.min(...xs),minY=Math.min(...ys),rangeX=Math.max(1,Math.max(...xs)-minX),rangeY=Math.max(1,Math.max(...ys)-minY);const points=Object.fromEntries(towns.map(s=>[s.id,{x:90+(n(s.x)-minX)/rangeX*620,y:70+(n(s.y)-minY)/rangeY*170}]));const edges=snap.regional_metrics?.network_edges||[],routes=snap.routes||[];let lines='';
const draw=(e,i,dashed)=>{const a=points[e.exporter],b=points[e.importer];if(!a||!b)return '';const bend=(i%3-1)*25+(e.exporter<e.importer?18:-18),mx=(a.x+b.x)/2+bend,my=(a.y+b.y)/2-bend,volume=n(e.volume),color=resourceColors[e.resource]||'#a8bdbb';return `<path d="M${a.x} ${a.y} Q${mx} ${my} ${b.x} ${b.y}" fill="none" stroke="${color}" stroke-width="${dashed?1.5:Math.min(8,2+Math.log1p(volume))}" stroke-opacity=".7" ${dashed?'stroke-dasharray="6 5"':''} marker-end="url(#arrow)"><title>${esc(townName(snap,e.exporter))} → ${esc(townName(snap,e.importer))}: ${esc(e.resource)} ${fmt(volume)} units${dashed?' · current route':''}</title></path>`;};edges.forEach((e,i)=>{lines+=draw(e,i,false);});routes.filter(r=>r.active!==false&&n(r.expires)>n(snap.tick)&&!edges.some(e=>e.exporter===r.exporter&&e.importer===r.importer&&e.resource===r.resource)).forEach((r,i)=>{lines+=draw(r,i,true);});
byId('map').innerHTML=`<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="12" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8" fill="#9bbab4"/></marker><pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#2c4951"/></pattern></defs><rect width="800" height="330" rx="12" fill="url(#grid)"/>`+lines+towns.map((s,i)=>{const p=points[s.id],r=Math.min(32,18+Math.sqrt(n(s.population))*.45);return `<g><circle cx="${p.x}" cy="${p.y}" r="${r+5}" fill="none" stroke="${s.id===townId?colors[i%colors.length]:'transparent'}"/><circle cx="${p.x}" cy="${p.y}" r="${r}" fill="#11262e" stroke="${colors[i%colors.length]}" stroke-width="3"><title>${esc(s.name)} · ${fmt(s.population)} residents</title></circle><text x="${p.x}" y="${p.y+5}" fill="${colors[i%colors.length]}" text-anchor="middle" font-size="14">${fmt(s.population)}</text><text x="${p.x}" y="${p.y+r+22}" fill="#e8eeea" text-anchor="middle" font-size="14">${esc(s.name)}</text></g>`}).join('');
const isolated=snap.regional_metrics?.isolated_settlements||[];byId('isolation').textContent=isolated.length?isolated.length+' settlements without an active trade connection':'Every settlement has an active trade connection';}
function renderPolitics(snap){const town=currentTown(snap),all=snap.diplomacy||{},institutions=snap.institutions||[],pairs=snap.settlements.filter(s=>s.id!==town.id).map(other=>{const value=n(all[town.id+':'+other.id]??all[other.id+':'+town.id]);const embargoes=institutions.filter(i=>i.active!==false&&(i.settlement_id===town.id&&i.rules?.embargoes?.[other.id]||i.settlement_id===other.id&&i.rules?.embargoes?.[town.id]));return `<article class="entry"><strong>${esc(town.name)} ↔ ${esc(other.name)}</strong><p class="hint">Diplomatic confidence <span class="${value<0?'negative':'positive'}">${fmt(value)}</span> · ${embargoes.length?'Sponsoring institution embargo':'No sponsoring embargo'}</p></article>`}).join('');byId('diplomacy').innerHTML=`<div class="callout hint">${esc(town.name)}: ${town.migration_open===false?'closed to incoming represented migration':'open to incoming represented migration'}. An institution can refuse a route without making every citizen hostile.</div>`+pairs;
const routes=(snap.routes||[]).filter(r=>r.exporter===town.id||r.importer===town.id);byId('routes').innerHTML=routes.length?routes.slice(-15).reverse().map(r=>`<article class="entry"><div class="row"><strong>${esc(townName(snap,r.exporter))} → ${esc(townName(snap,r.importer))}</strong><span class="badge">${esc(r.status||(r.active!==false&&n(r.expires)>n(snap.tick)?'Active':'Inactive'))}</span></div><p>${esc(r.resource)} · ${fmt(r.quota)} units / year · ${fmt(r.unit_price)} coins / unit</p><div class="hint">${fmt(r.volume)} units shipped · Route #${esc(r.id)} · Expires tick ${fmt(r.expires)}</div></article>`).join(''):'<p class="empty">No negotiated route involves this settlement yet.</p>';}
function renderInstitutions(snap){const all=snap.institutions||[],agents=snap.agents||[],local=all.filter(i=>i.settlement_id===townId);byId('institutionCount').textContent=local.filter(i=>i.active!==false).length+' active / '+local.length+' recorded';byId('institutions').innerHTML=local.length?local.map(i=>`<article class="institution"><div class="row"><h3>${esc(i.name)}</h3><span class="badge ${i.active===false?'negative':'positive'}">${esc(i.purpose||'cooperative')} · ${i.active===false?'Collapsed':'Active'}</span></div><p class="hint">Members: ${(i.members||[]).map(id=>esc(agents.find(a=>a.id===id)?.name||'Person #'+id)).join(', ')||'No current members'}</p><div class="inventory">${['food','wood','iron'].map(r=>`<span>${esc(r)} <b>${fmt(i.inventory?.[r])}</b></span>`).join('')}<span>Treasury <b>${fmt(i.treasury)}</b></span></div><details><summary>Rules and decisions (${fmt((i.decisions||[]).length)})</summary><pre>${esc(JSON.stringify(i.rules||{},null,2))}</pre>${(i.decisions||[]).slice(-8).reverse().map(d=>`<article class="entry"><strong>${esc(String(d.kind).replaceAll('_',' '))}</strong> <span class="badge">${esc(d.status)}</span><pre>${esc(JSON.stringify(d.params||{},null,2))}</pre></article>`).join('')}</details></article>`).join(''):'<p class="empty">No organization has formed here by this year.</p>';}
function renderNegotiations(snap){const institutions=(snap.institutions||[]).filter(i=>i.settlement_id===townId);const decisions=institutions.flatMap(i=>(i.decisions||[]).filter(d=>['trade_terms','embargo','migration_policy','specialization'].includes(d.kind)).map(d=>({...d,institution:i.name}))).sort((a,b)=>n(b.created)-n(a.created));const outcomes=snap.regional_metrics?.negotiation_outcomes||{},m=snap.metrics||{};byId('negotiationTotals').textContent='Regional terms: '+fmt(outcomes.proposed??m.negotiation_attempts)+' proposed · '+fmt(outcomes.agreed)+' enacted · '+fmt(outcomes.rejected)+' rejected · '+fmt(outcomes.expired)+' expired. Two reciprocal mandates open one agreement.';byId('negotiations').innerHTML=decisions.length?decisions.slice(0,35).map(d=>{const p=d.params||{},votes=Object.values(d.votes||{}),yes=votes.filter(v=>v.approve===true).length,no=votes.filter(v=>v.approve===false).length;return `<article class="entry"><div class="row"><strong>${esc(String(d.kind).replaceAll('_',' '))}</strong><span class="badge ${['rejected','expired'].includes(d.status)?'negative':''}">${esc(d.status)}</span></div><p>${esc(d.institution)}</p><div class="hint">${d.kind==='trade_terms'?esc(p.direction)+' '+esc(p.resource)+' · '+fmt(p.quota)+' / year at '+fmt(p.unit_price)+' coins · '+esc(townName(snap,p.destination)):esc(JSON.stringify(p))}<br>${fmt(yes)} yes / ${fmt(no)} no · Proposed tick ${fmt(d.created)}</div><details><summary>Recorded votes and authority</summary><pre>${esc(JSON.stringify({electorate:d.electorate,votes:d.votes},null,2))}</pre></details></article>`}).join(''):'<p class="empty">No political or commercial proposal is recorded here yet. Failed negotiations and isolation remain possible.</p>';}
function beforeSnapshot(entries,snap,count){return entries.slice(0,count??entries.length).filter(e=>n(e.year)<=n(snap.year)&&(n(e.year)<n(snap.year)||e.tick===undefined||n(e.tick)<=n(snap.tick)));}
function renderEvents(snap){const town=currentTown(snap),kind=byId('eventFilter').value,entries=beforeSnapshot(data.events||[],snap,snap.event_count).filter(e=>(!kind||e.kind===kind)&&(!e.settlement||e.settlement===town.name||String(e.message||'').includes(town.name)||e.exporter===town.id||e.importer===town.id)).slice(-55).reverse();byId('events').innerHTML=entries.length?entries.map(e=>`<article class="entry"><time>Year ${fmt(e.year)} · Tick ${fmt(e.tick)} · ${esc(e.kind).replaceAll('_',' ')}</time><p>${esc(e.message)}</p></article>`).join(''):'<p class="empty">No matching recorded events.</p>';}
function renderDecisions(snap,agents){const select=byId('personFilter'),previous=select.value;select.innerHTML=agents.map(a=>`<option value="${n(a.id)}">${esc(a.name)}</option>`).join('');select.value=agents.some(a=>String(a.id)===previous)?previous:String(agents[0]?.id??'');const id=n(select.value),entries=beforeSnapshot(data.decisions||[],snap,snap.decision_count).filter(d=>n(d.actor??d.proposal?.actor)===id).slice(-18).reverse();byId('decisions').innerHTML=agents.length&&entries.length?entries.map(d=>`<article class="entry"><div class="row"><time>Year ${fmt(d.year)} · Tick ${fmt(d.tick)} · ${esc(String(d.proposal?.type||'action').replaceAll('_',' '))}</time><span class="badge ${d.result?.success?'positive':'negative'}">${d.result?.success?'Accepted':'Rejected'}</span></div><p>${esc(d.rationale)}</p><div class="hint">${esc(d.result?.message)}</div><details><summary>Proposed action</summary><pre>${esc(JSON.stringify(d.proposal,null,2))}</pre></details></article>`).join(''):'<p class="empty">No decisions for this living person by the selected year.</p>';}
function drawChart(){const key=byId('chartMetric').value,values=snaps.map(s=>{const p=profile(s,townId),town=(s.settlements||[]).find(t=>t.id===townId);return key==='population'?n(p.population??town?.population):key==='wealth'?n(p.wealth??town?.treasury):key==='migration'?n(p.migration_in)-n(p.migration_out):sum(p[key]);});const low=Math.min(0,...values),high=Math.max(1,...values),range=Math.max(1,high-low),end=Math.max(1,n(data.year)),pts=snaps.map((s,i)=>[38+n(s.year)/end*920,164-(values[i]-low)/range*130]),selected=pts[current];byId('chart').innerHTML=`<line x1="38" x2="958" y1="164" y2="164" stroke="#2c4951"/><polyline points="${pts.map(p=>p.join(',')).join(' ')}" fill="none" stroke="#88cbb4" stroke-width="2.5"/><line x1="${selected[0]}" x2="${selected[0]}" y1="16" y2="166" stroke="#e1bd7d" stroke-dasharray="4 4"/><circle cx="${selected[0]}" cy="${selected[1]}" r="4" fill="#e1bd7d"/><text x="38" y="18" fill="#a8bdbb" font-size="11">Range ${fmt(low)}–${fmt(high)} · Selected ${fmt(values[current])}</text><text x="38" y="190" fill="#a8bdbb" font-size="11">Year 0</text><text x="900" y="190" fill="#a8bdbb" font-size="11">Year ${fmt(data.year)}</text>`;byId('chartHint').textContent=key==='wealth'?'Coins held by the settlement, local people, and local institutions; this is a stock, not GDP.':key==='migration'?'Cumulative incoming minus outgoing migration of represented individuals.':key==='imports'||key==='exports'?'Cumulative quantities of food, wood, and iron. Different resources have different unit prices.':'Aggregate population of the selected settlement.';}
slider.addEventListener('input',()=>{current=n(slider.value);render();});byId('townFilter').addEventListener('change',()=>{townId=n(byId('townFilter').value);render();});byId('eventFilter').addEventListener('change',()=>renderEvents(snaps[current]));byId('personFilter').addEventListener('change',()=>renderDecisions(snaps[current],(snaps[current].agents||[]).filter(a=>a.home===townId)));byId('chartMetric').addEventListener('change',drawChart);render();
</script></body></html>'''
    return template.replace('__ETERNIA_DATA__', encoded)


def make_migration_experiment_html(data):
    """Compare recorded choices without rerunning or steering any policy."""
    cards = []
    for case in data['cases']:
        summary = case['summary']
        first = case.get('evidence', {}).get('first_decision') or {}
        path = quote(case['name'], safe='')
        stats = [('First choice', summary['first_action'] or 'No decisions yet'),
                 ('Departures', summary['departures']), ('Arrivals', summary['arrivals']),
                 ('Returns', summary['returns']), ('Still traveling', summary['in_transit']),
                 ('Mining actions after arrival', summary['post_arrival_work'])]
        facts = ''.join(f'<div><dt>{escape(label)}</dt><dd>{escape(str(value))}</dd></div>'
                        for label, value in stats)
        cards.append(f'''<article><p class="eyebrow">{escape(case['name'].replace('_', ' '))}</p>
<h2>{escape(summary['actor_name'])}</h2><p>{escape(case['description'])}</p><dl>{facts}</dl>
<p class="reason">First decision: {escape(first.get('rationale', 'No decision recorded.'))}</p>
<p>First departure: {escape(str(summary['first_departure_tick']))} · First arrival: {escape(str(summary['first_arrival_tick']))} (simulation ticks)</p>
<p>Final personal coins: {escape(str(summary['final_goal_progress']))} / {escape(str(summary['goal_target']))} goal.</p>
<details><summary>Controlled initial conditions</summary><pre>{escape(json.dumps(case['metadata'], indent=2, ensure_ascii=False))}</pre></details>
<p class="links"><a href="{path}/report.html">Explore this history →</a><a href="{path}/history.json">History JSON</a></p></article>''')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Eternia v0.6.1 · Migration experiments</title>
<style>
:root{{color-scheme:dark;font-family:system-ui,sans-serif;background:#0a151c;color:#e8eeea}}
body{{margin:0}}main{{max-width:1160px;margin:auto;padding:48px 24px}}h1{{font-size:clamp(2rem,5vw,3.5rem);line-height:1.1;max-width:850px;margin:16px 0}}h2{{margin:8px 0 20px}}p{{line-height:1.65}}.eyebrow{{text-transform:uppercase;letter-spacing:.15em;font-size:.75rem;color:#88cbb4}}
.intro{{max-width:850px;color:#a8bdbb}}.cases{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:20px;margin:32px 0}}article{{padding:24px;border:1px solid #29434a;border-radius:16px;background:#11222b}}
dl{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:24px 0}}dt{{font-size:.8rem;color:#a8bdbb}}dd{{margin:4px 0;font-size:1.25rem}}a{{color:#88cbb4;text-underline-offset:4px}}.links{{display:flex;gap:20px;flex-wrap:wrap}}.reason{{border-left:2px solid #e1bd7d;padding-left:14px}}details{{border-top:1px solid #29434a;padding-top:16px}}summary{{cursor:pointer}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.8rem;line-height:1.5}}footer{{color:#a8bdbb;font-size:.9rem}}
</style></head><body><main><p class="eyebrow">Eternia / Society Engine v0.6.1</p>
<h1>Does opportunity lead to migration?</h1><p class="intro">Three matched starting conditions, one unchanged autonomous planner. Follow a miner facing distant work, available local work, or an impassable route. Choices and journey outcomes below come from the recorded simulation.</p>
<p>Seed {data['seed']} · {data['years']} simulated years · Four decision cycles per year · No scheduled shock</p>
<div class="cases">{''.join(cards)}</div><footer><p>These are controlled scenarios, not a claim that migration is common in the default historical world. Only initial conditions differ; people can decline, compete, repair routes, fail, or change plans. Longer runs can alter the conditions of a control case. “None” means the event was not observed.</p><a href="summary.json">Download conditions, summaries, and decision evidence</a></footer></main></body></html>'''


def make_physical_html(data):
    """Extend the regional observer with recorded transport and geography."""
    html = make_civilizations_html(data)
    html = html.replace('Eternia v0.5 · Interconnected Civilizations', 'Eternia v0.6.1 · The Physical World')
    html = html.replace('Eternia / Society Engine v0.5', 'Eternia / Society Engine v0.6.1')
    html = html.replace('The First Interconnected Civilizations</h1>', 'The Physical World</h1>')
    html = html.replace('Independent households and institutions build a shared regional history. Trade, refusal, migration, and isolation are outcomes to inspect.',
                        'Caravans cross rivers, roads, and mountain passes. Follow cargo, travelers, infrastructure, and the cost of distance.')
    html = html.replace('agents.filter(a=>a.home===town.id)', 'agents.filter(a=>a.home===town.id&&!a.journey)')
    html = html.replace('(snaps[current].agents||[]).filter(a=>a.home===townId)',
                        '(snaps[current].agents||[]).filter(a=>a.home===townId&&!a.journey)')
    panel = r'''<section class="panel" style="margin-top:24px" aria-label="Physical geography and logistics"><div class="row"><h2>The physical world</h2><span class="hint">Transport progresses once per simulation cycle</span></div><div class="stats" id="physicalStats"></div><div class="two equal"><div><svg id="physicalMap" viewBox="0 0 800 330" style="width:100%;height:330px" role="img" aria-label="Physical routes and journeys in progress"></svg><p class="hint">Blue routes are rivers; other lines are overland routes. Broken or restricted routes appear dashed. Moving markers show the last recorded position of caravans and migrants.</p><div id="mineralReserves"></div></div><div><h3>Roads and waterways</h3><div class="scroll" id="physicalLinks"></div></div></div><div class="row section"><h3>Journeys and deliveries</h3><span class="hint" id="physicalJourneyCount"></span></div><div class="scroll" id="physicalJourneys"></div></section>'''
    html = html.replace('<div class="row section"><h2 style="margin:0">Settlements and economic structure</h2>', panel + '<div class="row section"><h2 style="margin:0">Settlements and economic structure</h2>')
    script = r'''<script>
function renderPhysical(){const snap=snaps[current],metrics=snap.physical_metrics||{},links=snap.links||[],journeys=snap.journeys||[],towns=snap.settlements||[],active=journeys.filter(j=>j.status==='in_transit');
const stats=[['Caravans sent',metrics.caravans_dispatched],['Delivered',metrics.caravans_delivered],['Failed',metrics.caravans_failed],['Traveling',active.length],['Food consumed',metrics.supplies_consumed],['Road repairs',metrics.road_repairs]];byId('physicalStats').innerHTML=stats.map(([label,value])=>`<div><small>${esc(label)}</small><strong class="value">${fmt(value)}</strong></div>`).join('');
const xs=towns.map(s=>n(s.x)),ys=towns.map(s=>n(s.y)),minX=Math.min(...xs),minY=Math.min(...ys),rangeX=Math.max(1,Math.max(...xs)-minX),rangeY=Math.max(1,Math.max(...ys)-minY),points=Object.fromEntries(towns.map(s=>[s.id,{x:90+(n(s.x)-minX)/rangeX*620,y:70+(n(s.y)-minY)/rangeY*170}]));
const name=id=>townName(snap,id),linkName=l=>name(l.a)+' ↔ '+name(l.b),owner=id=>(snap.institutions||[]).find(i=>i.id===id)?.name||'Public route';
let drawing='<rect width="800" height="330" rx="12" fill="#0a1b22"/>';
for(const link of links){const a=points[link.a],b=points[link.b];if(!a||!b)continue;const closed=link.closed||n(link.condition)<=.12,color=closed?'#e49a8e':link.terrain==='river'?'#91b5df':'#c1ac80';drawing+=`<path d="M${a.x} ${a.y} L${b.x} ${b.y}" fill="none" stroke="${color}" stroke-width="${link.terrain==='river'?7:3+Math.max(0,n(link.condition))*3}" stroke-opacity=".7" ${closed?'stroke-dasharray="8 6"':''}><title>${esc(linkName(link))} · ${esc(link.terrain)} · condition ${fmt(n(link.condition)*100)}%</title></path><text x="${(a.x+b.x)/2}" y="${(a.y+b.y)/2-13}" text-anchor="middle" fill="#a8bdbb" font-size="11">${esc(link.terrain)} · ${fmt(link.distance)}</text>`;}
for(const journey of active){const leg=n(journey.leg??journey.leg_index),link=links.find(l=>l.id===(journey.path||[])[leg]);if(!link)continue;let from=journey.node??journey.origin;for(let i=0;journey.node===undefined&&i<leg;i++){const prior=links.find(l=>l.id===(journey.path||[])[i]);if(prior)from=prior.a===from?prior.b:prior.a;}const to=link.a===from?link.b:link.a,a=points[from],b=points[to];if(!a||!b)continue;const ratio=Math.max(0,Math.min(1,n(journey.progress)/Math.max(1,n(link.distance)))),x=a.x+(b.x-a.x)*ratio,y=a.y+(b.y-a.y)*ratio;drawing+=`<circle cx="${x}" cy="${y}" r="${journey.kind==='caravan'?7:5}" fill="${journey.kind==='caravan'?'#e1bd7d':'#88cbb4'}" stroke="#0a151c" stroke-width="2"><title>${esc(journey.kind)} #${fmt(journey.id)} · ${esc(name(journey.origin))} → ${esc(name(journey.returning?journey.origin:journey.destination))}</title></circle>`;}
drawing+=towns.map((town,i)=>{const p=points[town.id];return `<g><circle cx="${p.x}" cy="${p.y}" r="23" fill="#11262e" stroke="${colors[i%colors.length]}" stroke-width="3"/><text x="${p.x}" y="${p.y+5}" text-anchor="middle" fill="#e8eeea" font-size="12">${fmt(town.population)}</text><text x="${p.x}" y="${p.y+46}" text-anchor="middle" fill="#e8eeea" font-size="14">${esc(town.name)}</text></g>`}).join('');byId('physicalMap').innerHTML=drawing;
byId('physicalLinks').innerHTML=links.map(link=>`<article class="entry"><div class="row"><strong>${esc(linkName(link))}</strong><span class="badge ${link.closed||n(link.condition)<=.12?'negative':'positive'}">${link.closed?'Restricted':n(link.condition)<=.12?'Impassable':'Passable'}</span></div><p>${esc(link.terrain)} · Distance ${fmt(link.distance)} · Condition ${fmt(n(link.condition)*100)}%</p><div class="hint">Base capacity ${fmt(link.capacity)} load units; condition-adjusted limit ${fmt(n(link.capacity)*n(link.condition))} · Base speed ${fmt(link.speed)} distance / cycle<br>Accident risk per travel cycle at this condition ${fmt(Math.min(1,n(link.risk)*(1.5-n(link.condition)))*100)}% · ${esc(owner(link.owner))}</div></article>`).join('')||'<p class="empty">No physical routes recorded.</p>';
const reserves=snap.mineral_reserves||{};byId('mineralReserves').innerHTML='<h3>Unextracted mineral reserves</h3><p class="hint">Historical observer data. NPCs receive remembered mining evidence, not these underground totals.</p>'+towns.map(town=>{const value=reserves[town.id];return `<p class="hint">${esc(town.name)}: ${fmt(typeof value==='object'?value.remaining??value.iron:value)} units</p>`}).join('');
byId('physicalJourneyCount').textContent=active.length+' traveling / '+(snap.journey_count??journeys.length)+' recorded';byId('physicalJourneys').innerHTML=journeys.length?journeys.slice(-30).reverse().map(j=>{const cargo=j.delivered_cargo||j.lost_cargo||j.cargo||{},amount=typeof cargo==='object'?stock(cargo):String(cargo),supplies=j.supplies??j.food;return `<article class="entry"><div class="row"><strong>${esc(j.kind)} #${fmt(j.id)} · ${esc(name(j.origin))} → ${esc(name(j.returning?j.origin:j.destination))}</strong><span class="badge ${j.status==='failed'?'negative':''}">${esc(j.status==='in_transit'&&j.returning?'returning':j.status)}</span></div><p>${j.kind==='caravan'?'Cargo: '+esc(amount):'Traveler: '+esc((snap.agents||[]).find(a=>a.id===j.actor)?.name||'Person #'+j.actor)}</p><div class="hint">Departed tick ${fmt(j.created??j.departed)} · Planned duration ${fmt(j.duration)} cycles${j.estimated_risk!==undefined?'; estimated journey accident risk '+fmt(n(j.estimated_risk)*100)+'% at departure conditions':''}; supplies remaining ${fmt(supplies)}${j.kind==='caravan'?'; escrow '+fmt(j.escrow)+' coins':''} · ${fmt((j.path||[]).length)} route legs${j.arrived!==undefined?' · Arrived tick '+fmt(j.arrived):''}${j.reason?' · '+esc(j.reason):''}</div></article>`}).join(''):'<p class="empty">No journey has departed by this recorded year.</p>';}
slider.addEventListener('input',renderPhysical);byId('townFilter').addEventListener('change',renderPhysical);renderPhysical();
</script>'''
    return html.replace('</body></html>', script + '</body></html>')


def make_community_html(data):
    """Render the community's recorded state, without rerunning its policies."""
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    template = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Eternia v0.3 · Community Observatory</title>
<style>
:root{color-scheme:dark;--bg:#0b1419;--panel:#122229;--line:#2b4249;--text:#e7eee9;--muted:#a3b9b7;--gold:#e3bd7e;--mint:#83cdb4;--red:#e18f82}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 90% 0,#254337 0,transparent 46%),var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}main{max-width:1360px;padding:42px 24px 72px;margin:auto}h1{font-size:clamp(32px,5vw,54px);letter-spacing:-2px;line-height:1.1;margin:12px 0}h2{font-size:19px;letter-spacing:-.3px;margin:0 0 14px}h3{font-size:20px;margin:6px 0 0}p{color:var(--muted);margin:8px 0 18px}.eyebrow,small{font-size:11px;letter-spacing:1.6px;text-transform:uppercase;color:var(--gold)}.header{display:flex;justify-content:space-between;align-items:start;gap:24px}.stamp{padding:12px 16px;border:1px solid var(--line);border-radius:12px;color:var(--mint);white-space:nowrap}.panel,.agent{border:1px solid var(--line);background:var(--panel);border-radius:16px;padding:22px;min-width:0}.timeline{margin:22px 0}.row{display:flex;justify-content:space-between;align-items:center;gap:14px}.muted,.hint{color:var(--muted);font-size:12px}.stats{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:24px}.stats>div{border-left:2px solid var(--line);padding:8px 14px}.value{display:block;font-size:28px;letter-spacing:-1px;font-weight:700}.agents{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}.agent{padding:18px;position:relative}.role{color:var(--mint);font-size:12px}.badge{font-size:11px;padding:2px 7px;border:1px solid var(--line);border-radius:20px;color:var(--muted)}.goal{min-height:45px;font-size:12px;margin:12px 0}.inventory{display:grid;grid-template-columns:1fr 1fr;gap:7px;font-size:12px;color:var(--muted);margin:14px 0}.inventory b{color:var(--text);font-weight:600}progress{display:block;width:100%;height:6px;accent-color:var(--mint);margin:8px 0 4px}.two{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}#network{width:100%;height:290px;display:block}#chart{width:100%;height:200px;display:block}.scroll{max-height:370px;overflow:auto;scrollbar-color:var(--line) transparent}article{padding:12px 0;border-bottom:1px solid var(--line)}article:last-child{border-bottom:0}article p{color:var(--text);margin:6px 0;font-size:13px}time{font-size:11px;color:var(--gold)}.empty{padding:20px 0;color:var(--muted);font-size:13px}label{font-size:12px;color:var(--muted)}select,button{font:inherit;font-size:12px;border:1px solid var(--line);border-radius:8px;background:#0d1b21;color:var(--text);padding:7px 10px}select{max-width:210px}button{cursor:pointer}button:hover,button:focus-visible{border-color:var(--mint)}input[type=range]{width:100%;accent-color:var(--mint);margin:18px 0 6px}details{font-size:12px;margin-top:10px;color:var(--muted)}summary{cursor:pointer;color:var(--mint)}pre{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.6;font-size:11px}.offer{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid var(--line);font-size:13px}.offer span{color:var(--muted)}.accepted{color:var(--mint)}.rejected{color:var(--red)}.section-label{margin:28px 0 12px}.footer{font-size:12px;margin:26px 0 0;max-width:920px}svg text{font-family:inherit}
@media(max-width:1100px){.agents{grid-template-columns:repeat(3,minmax(0,1fr))}.stats{grid-template-columns:repeat(3,1fr)}}
@media(max-width:720px){main{padding:24px 16px 46px}.header{display:block}.stamp{display:inline-block;margin:8px 0}.two{grid-template-columns:1fr}.agents{grid-template-columns:repeat(2,minmax(0,1fr))}.panel{padding:18px}.stats>div{padding:6px 10px}.value{font-size:24px}.row{flex-wrap:wrap}.goal{min-height:0}}
@media(max-width:430px){.agents{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}.inventory{grid-template-columns:repeat(4,1fr)}h1{letter-spacing:-1px}}
</style></head><body><main>
<header class="header"><div><div class="eyebrow">Eternia / Society Engine v0.3</div><h1>Five lives. One shared world.</h1><p>Follow the trades, tensions, and knowledge that cross generations.</p></div><div class="stamp" id="runStamp"></div></header>
<section class="panel timeline" aria-label="Recorded history timeline"><div class="row"><h2 style="margin:0">Community history</h2><strong id="yearLabel"></strong></div><input type="range" id="timeline" min="0" step="1" aria-label="Select recorded year"><div class="row hint"><span>Year 0 · Five founders</span><span id="endLabel"></span></div></section>
<div class="stats" id="stats" aria-live="polite"></div>
<div class="row section-label"><h2 style="margin:0">The community</h2><span class="hint">Needs, goals, and property at the selected year</span></div><section id="agents" class="agents" aria-label="Living community members"></section>
<section id="institutionPanel" hidden style="margin-top:24px"><div class="row section-label"><h2 style="margin:0">Institutions and collective decisions</h2><span class="hint" id="institutionSummary"></span></div><p class="hint">Members contribute existing resources, propose decisions, and vote. Approved authority and available funds are checked again before execution.</p><div id="institutions" class="two"></div><section class="panel" style="margin-top:16px"><h2>Settlement policy</h2><div id="settlementPolicies"></div><p class="hint" style="margin-bottom:0">These settings connect approved decisions to annual production and exchange. Production remains an aggregate population model.</p></section></section>
<div class="two"><section class="panel"><div class="row"><h2>Relationships</h2><span class="hint">Trust, directed from one person to another</span></div><svg id="network" viewBox="0 0 520 290" role="img" aria-label="Community relationship network"></svg><p class="hint" style="margin-bottom:0">Green: trust · Coral: distrust · Stronger lines indicate stronger relationships. Hover a line or person for details.</p></section>
<section class="panel"><div class="row"><h2>Open exchange</h2><span class="badge" id="offerCount"></span></div><div class="scroll" id="offers"></div><p class="hint" style="margin:14px 0 0">Offers reserve the owner's goods or coins. Another person must independently accept the terms.</p></section></div>
<div class="two"><section class="panel"><div class="row"><h2>Historical record</h2><label>Show <select id="eventFilter" aria-label="Filter historical events"><option value="">All events</option></select></label></div><div class="scroll" id="events"></div></section>
<section class="panel"><div class="row"><h2>Inside a decision</h2><label>Person <select id="personFilter" aria-label="Choose a community member"></select></label></div><div class="scroll" id="decisions"></div></section></div>
<section class="panel" style="margin-top:16px"><div class="row"><h2>Across the years</h2><label>Measure <select id="chartMetric" aria-label="Choose history chart measure"><option value="population">Population</option><option value="coins">Personal coins</option><option value="knowledge">People with reproduced knowledge</option><option value="trades">Completed peer trades</option></select></label></div><svg id="chart" viewBox="0 0 1000 200" role="img" aria-label="Recorded community measure over time"></svg></section>
<details class="panel" style="margin-top:16px"><summary>Resource accounting and experiment rules</summary><div id="accounting"></div><p class="hint">Trades move existing resources between people. Production and consumption are explicit flows; annual population dynamics are aggregate approximations. A policy chooses actions from public observations; the world validates them. A successful run is evidence to inspect, not proof of open-ended intelligence.</p></details>
<p class="footer">This is an offline, seeded experiment using classical goal policies. Different personal incentives can produce cooperation and competition under programmed rules. No LLM, network connection, or guaranteed partnership is involved. Every card and event comes from the recorded run.</p>
</main><script>
const data=__ETERNIA_DATA__;
const snaps=data.snapshots, byId=id=>document.getElementById(id), slider=byId('timeline');
const n=value=>Number.isFinite(Number(value))?Number(value):0;
const fmt=value=>n(value).toLocaleString('en-US',{maximumFractionDigits:1});
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const colors=['#83cdb4','#e3bd7e','#9fb8eb','#dca7c7','#b9c780'];
const institutional=data.mode==='institutions';
let current=snaps.length-1;
slider.max=Math.max(0,current);slider.value=current;
byId('runStamp').textContent='Seed '+data.seed+' · '+fmt(data.ticks_per_year||4)+' cycles / year';
byId('endLabel').textContent='Year '+fmt(data.year);
const kinds=[...new Set((data.events||[]).map(e=>e.kind))].sort();
byId('eventFilter').innerHTML+=[...kinds].map(k=>`<option value="${esc(k)}">${esc(k).replaceAll('_',' ')}</option>`).join('');
function goalLabel(a){const g=a.goal||{};const kind=String(g.kind||a.role);if(kind.includes('house')||a.role==='builder')return 'Build '+fmt(g.target||3)+' houses';if(kind.includes('knowledge')||a.role==='researcher')return 'Understand unusual minerals';if(kind.includes('food')||a.role==='farmer')return 'Secure '+fmt(g.target||12)+' food';if(a.role==='merchant')return 'Grow trading wealth to '+fmt(g.target||120)+' coins';return 'Earn '+fmt(g.target||a.wealth_goal||60)+' coins';}
function goalProgress(a){const g=a.goal||{},inv=a.inventory||{};let value=inv.coins||0,target=g.target||a.wealth_goal||60;if(a.role==='builder'){value=(a.structures||{}).house||0;target=g.target||3;}if(a.role==='researcher'){value=a.knowledge||0;target=2;}if(a.role==='farmer'){value=inv.food||0;target=g.target||12;}return [n(value),Math.max(1,n(target))];}
function render(){
const snap=snaps[current],agents=snap.agents||[],metrics=snap.metrics||{},towns=snap.settlements||[];
byId('yearLabel').textContent='Year '+fmt(snap.year)+' · Tick '+fmt(snap.tick||0);
const stats=[['Population',snap.population],['Living individuals',agents.length],['Peer trades',metrics.trades||0],['Conflicts',metrics.conflicts||0],['Cooperations',metrics.cooperations||0],['Knowledge transfers',metrics.knowledge_transfers||0]];
byId('stats').innerHTML=stats.map(([label,value])=>`<div><small>${esc(label)}</small><strong class="value">${fmt(value)}</strong></div>`).join('');
byId('agents').innerHTML=agents.length?agents.map((a,i)=>{const inv=a.inventory||{},[value,target]=goalProgress(a),town=towns.find(t=>t.id===a.home);return `<article class="agent" style="border-top:3px solid ${colors[i%colors.length]}"><div class="row"><span class="role">${esc(a.role)}</span><span class="badge">Generation ${fmt(a.generation||0)}</span></div><h3>${esc(a.name)}</h3><div class="hint">${esc(town?.name||'Unknown settlement')} · Age ${fmt(a.age)}</div><div class="goal">${esc(goalLabel(a))}<progress value="${value}" max="${target}" aria-label="${esc(a.name)} goal progress"></progress><span class="hint">${fmt(value)} / ${fmt(target)}</span></div><div class="inventory">${['food','wood','iron','coins'].map(r=>`<span>${esc(r)} <b>${fmt(inv[r])}</b></span>`).join('')}</div><div class="hint">Hunger ${fmt(a.hunger)} · Energy ${fmt(a.energy)}<br>Reputation ${fmt(n(a.reputation)*100)}% · Knowledge ${fmt(a.knowledge)}/2</div><details><summary>Skills and remembered experiences</summary><p class="hint">${esc((a.skills||[]).join(', '))}</p><pre>${esc(JSON.stringify((a.memory||[]).slice(-5),null,2))}</pre></details></article>`}).join(''):'<p class="empty">No living named agents at this point.</p>';
renderNetwork(agents);renderOffers(snap,agents);renderEvents(snap);renderDecisions(snap,agents);drawChart();
renderInstitutions(snap,agents,towns);
const ledger=snap.ledger||{};byId('accounting').innerHTML=`<p class="hint">Cumulative production: ${['food','wood','iron','coins'].map(r=>esc(r)+' '+fmt((ledger.produced||{})[r])).join(' · ')}<br>Cumulative consumption: ${['food','wood','iron','coins'].map(r=>esc(r)+' '+fmt((ledger.consumed||{})[r])).join(' · ')}</p>`;
}
function renderInstitutions(snap,agents,towns){
byId('institutionPanel').hidden=!institutional;if(!institutional)return;
const institutions=snap.institutions||[],metrics=snap.metrics||{};
byId('institutionSummary').textContent=fmt(metrics.institutions_formed)+' formed · '+fmt(metrics.proposals_passed)+' decisions enacted · '+fmt(metrics.institutions_collapsed)+' collapsed'+(metrics.food_distributed!==undefined?' · '+fmt(metrics.food_distributed)+' food released':'');
byId('institutions').innerHTML=institutions.length?institutions.map(inst=>{const members=Array.from(inst.members||[]),inventory=inst.inventory||{},town=towns.find(t=>t.id===inst.settlement_id),decisions=inst.decisions||[];return `<article class="panel"><div class="row"><h3>${esc(inst.name)}</h3><span class="badge ${inst.active===false?'rejected':'accepted'}">${inst.active===false?'Collapsed':'Active'}</span></div><div class="hint">${esc(town?.name||'Settlement '+inst.settlement_id)} · Institution #${esc(inst.id)}</div><p class="hint" style="margin-top:12px">Members: ${members.length?members.map(id=>esc(agents.find(a=>a.id===id)?.name||'Person #'+id)).join(', '):'No current members'}</p><div class="inventory">${['food','wood','iron'].map(r=>`<span>${esc(r)} <b>${fmt(inventory[r])}</b></span>`).join('')}<span>Treasury <b>${fmt(inst.treasury)}</b></span></div><details><summary>Rules and collective decisions (${fmt(inst.decision_count??decisions.length)})</summary><pre>${esc(JSON.stringify(inst.rules||{},null,2))}</pre><div class="scroll">${decisions.length?decisions.slice(-12).reverse().map(d=>`<article><div class="row"><strong>${esc(String(d.kind||d.type||'proposal').replaceAll('_',' '))}</strong><span class="badge">${esc(d.status||'pending')}</span></div><div class="hint">Proposal #${esc(d.id)} · ${esc(JSON.stringify(d.params||{}))}</div><pre>${esc(JSON.stringify(d.votes||{},null,2))}</pre>${d.enacted!==undefined?`<div class="hint">Executed at tick ${fmt(d.enacted)}</div>`:''}</article>`).join(''):'<p class="empty">No decisions recorded.</p>'}</div></details></article>`}).join(''):'<p class="empty">No institution has formed by this year. Formation and participation depend on individual decisions.</p>';
const policies=snap.settlement_policies||{};const entries=Array.isArray(policies)?policies.map((p,i)=>[p.settlement_id??i,p]):Object.entries(policies);
byId('settlementPolicies').innerHTML=entries.length?entries.map(([id,p])=>{const town=towns.find(t=>String(t.id)===String(id));return `<article><strong>${esc(town?.name||'Settlement '+id)}</strong><p class="hint">Member levy ${fmt(n(p.tax_rate)*100)}% · Communal labor ${fmt(n(p.communal_labor)*100)}% · Granaries ${fmt(p.granaries??(town?.buildings||{}).granary)} · Added storage ${fmt(p.granary_capacity)} food<br>Trade partners: ${esc((p.trade_partners||[]).map(partner=>towns.find(t=>t.id===partner)?.name||partner).join(', ')||'None')}</p></article>`}).join(''):'<p class="hint">No enacted settlement policies are recorded at this point.</p>';
}
function renderNetwork(agents){
const count=agents.length,positions=agents.map((a,i)=>({id:a.id,x:260+Math.cos(i*2*Math.PI/Math.max(1,count)-Math.PI/2)*190,y:145+Math.sin(i*2*Math.PI/Math.max(1,count)-Math.PI/2)*100}));let edges='';
agents.forEach((a,i)=>{agents.forEach((b,j)=>{if(i===j)return;const trust=n((a.trust||{})[b.id]);if(Math.abs(trust)<.005)return;const p=positions[i],q=positions[j],dx=q.x-p.x,dy=q.y-p.y,len=Math.max(1,Math.hypot(dx,dy)),ox=-dy/len*3,oy=dx/len*3;edges+=`<line x1="${p.x+ox}" y1="${p.y+oy}" x2="${q.x+ox}" y2="${q.y+oy}" stroke="${trust>0?'#83cdb4':'#e18f82'}" stroke-opacity="${Math.min(.9,.2+Math.abs(trust)*.6)}" stroke-width="${1+Math.abs(trust)*4}"><title>${esc(a.name)} → ${esc(b.name)}: ${fmt(trust)} trust</title></line>`;});});
byId('network').innerHTML=edges+agents.map((a,i)=>{const p=positions[i];return `<g><circle cx="${p.x}" cy="${p.y}" r="21" fill="#122229" stroke="${colors[i%colors.length]}" stroke-width="2"><title>${esc(a.name)} · ${esc(a.role)} · reputation ${fmt(n(a.reputation)*100)}%</title></circle><text x="${p.x}" y="${p.y+4}" text-anchor="middle" fill="${colors[i%colors.length]}" font-size="12">${esc(String(a.name).slice(0,1))}</text><text x="${p.x}" y="${p.y+37}" text-anchor="middle" fill="#e7eee9" font-size="11">${esc(a.name)}</text></g>`}).join('');
}
function renderOffers(snap,agents){const offers=snap.offers||[];byId('offerCount').textContent=offers.length+' active';byId('offers').innerHTML=offers.length?offers.map(o=>{const actor=agents.find(a=>a.id===o.actor);return `<div class="offer"><div><strong>${esc(actor?.name||'Agent '+o.actor)}</strong><br><span>${esc(o.direction==='buy'?'Wants to buy':'Offers to sell')} ${fmt(o.amount)} ${esc(o.resource)}</span></div><div>${fmt(o.unit_price)} coins / unit<br><span>Offer #${esc(o.id)}</span></div></div>`}).join(''):'<p class="empty">No open offers. Exchanges depend on what people currently need and can afford.</p>';}
function atTime(entry,snap){return entry.year<=snap.year&&(entry.year<snap.year||entry.tick===undefined||entry.tick<=snap.tick);}
function renderEvents(snap){const kind=byId('eventFilter').value;const recorded=(data.events||[]).slice(0,snap.event_count??data.events.length);const events=recorded.filter(e=>atTime(e,snap)&&(!kind||e.kind===kind)).slice(-80).reverse();byId('events').innerHTML=events.length?events.map(e=>`<article><time>Year ${fmt(e.year)} · Tick ${fmt(e.tick||0)} · ${esc(e.kind).replaceAll('_',' ')}</time><p>${esc(e.message)}</p></article>`).join(''):'<p class="empty">No matching events by this year.</p>';}
function renderDecisions(snap,agents){const select=byId('personFilter'),previous=select.value;select.innerHTML=agents.map(a=>`<option value="${n(a.id)}">${esc(a.name)}</option>`).join('');if(agents.some(a=>String(a.id)===previous))select.value=previous;const id=n(select.value);const recorded=(data.decisions||[]).slice(0,snap.decision_count??(data.decisions||[]).length);const decisions=recorded.filter(d=>atTime(d,snap)&&n(d.actor??d.proposal?.actor)===id).slice(-20).reverse();byId('decisions').innerHTML=decisions.length?decisions.map(d=>{const result=d.result||{},p=d.proposal||{};return `<article><time>Year ${fmt(d.year)} · Tick ${fmt(d.tick||0)} · ${esc(p.type||'action').replaceAll('_',' ')}</time><span class="badge ${result.success?'accepted':'rejected'}">${result.success?'Accepted':'Rejected'}</span><p>${esc(d.rationale||'')}</p><div class="hint">${esc(result.message||'')}</div><details><summary>Proposed action</summary><pre>${esc(JSON.stringify(p,null,2))}</pre></details></article>`}).join(''):'<p class="empty">No recorded decisions for this person by this year.</p>';}
function drawChart(){const key=byId('chartMetric').value,values=snaps.map(s=>key==='coins'?(s.agents||[]).reduce((sum,a)=>sum+n(a.inventory?.coins),0):key==='knowledge'?(s.agents||[]).filter(a=>a.knowledge===2).length:key==='trades'?n(s.metrics?.trades):n(s.population));const max=Math.max(1,...values),end=Math.max(1,n(data.year)),pts=snaps.map((s,i)=>[36+n(s.year)/end*920,166-values[i]/max*130]),selected=pts[current];byId('chart').innerHTML=`<line x1="36" x2="956" y1="166" y2="166" stroke="#2b4249"/><polyline points="${pts.map(p=>p.join(',')).join(' ')}" fill="none" stroke="#83cdb4" stroke-width="2.5"/><line x1="${selected[0]}" x2="${selected[0]}" y1="18" y2="167" stroke="#e3bd7e" stroke-dasharray="4 4"/><circle cx="${selected[0]}" cy="${selected[1]}" r="4" fill="#e3bd7e"/><text x="36" y="18" fill="#a3b9b7" font-size="11">Max ${fmt(Math.max(...values))} · Selected ${fmt(values[current])}</text><text x="36" y="190" fill="#a3b9b7" font-size="11">Year 0</text><text x="900" y="190" fill="#a3b9b7" font-size="11">Year ${fmt(data.year)}</text>`;}
slider.addEventListener('input',()=>{current=n(slider.value);render();});byId('eventFilter').addEventListener('change',()=>renderEvents(snaps[current]));byId('personFilter').addEventListener('change',()=>renderDecisions(snaps[current],snaps[current].agents||[]));byId('chartMetric').addEventListener('change',drawChart);render();
</script></body></html>'''
    if data.get('mode') == 'institutions':
        template = template.replace('Eternia v0.3 · Community Observatory', 'Eternia v0.4 · Institutional Observatory')
        template = template.replace('Eternia / Society Engine v0.3', 'Eternia / Society Engine v0.4')
        template = template.replace('Five lives. One shared world.', 'A community that can outlive its founders.')
        template = template.replace('Follow the trades, tensions, and knowledge that cross generations.',
                                    'Follow organizations, shared resources, votes, and their effects on settlement life.')
    return template.replace('__ETERNIA_DATA__', encoded)


def _sparkline(points, *, top=1., width=520, height=120, color='#88cbb4'):
    """A small offline SVG line for a list of {year, value} points."""
    if not points:
        return ''
    last = max(1, max(p['year'] for p in points))
    path = ' '.join(f'{20 + p["year"] / last * (width - 40):.1f},{height - 15 - p["value"] / top * (height - 30):.1f}'
                    for p in points)
    return (f'<svg viewBox="0 0 {width} {height}" style="width:100%;height:{height}px" role="img" '
            f'aria-label="Wealth Gini by year"><rect width="{width}" height="{height}" rx="8" fill="#0a1b22"/>'
            f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.5"/>'
            f'<text x="24" y="16" fill="#a8bdbb" font-size="11">Gini {top:g}</text>'
            f'<text x="20" y="{height - 2}" fill="#a8bdbb" font-size="11">year 0</text>'
            f'<text x="{width - 60}" y="{height - 2}" fill="#a8bdbb" font-size="11">year {last}</text></svg>')


def make_inequality_experiment_html(data):
    """Compare matched starting distributions of wealth from recorded yearly outcomes only."""
    labels = [('Wealth Gini at the start', 'start_gini'), ('Wealth Gini at the end', 'end_gini'),
              ('Mean fairness, last third', 'late_fairness'), ('Mean trust in neighbors, last third', 'late_trust'),
              ('Share in a cooperative, last third', 'late_cooperative_share'),
              ('Poverty share, last third', 'late_poverty_share'),
              ('Food insecure share, last third', 'late_food_insecure_share'),
              ('Poorest third, mean wealth', 'late_poorest_third_wealth'), ('Migrations', 'migrations'),
              ('Levies paid', 'levies_paid'), ('Rank mobility per decade', 'mean_decade_mobility'),
              ('Deaths from hunger', 'starvation_deaths')]
    cards = []
    for case in data['cases']:
        summary, path = case['summary'], quote(case['name'], safe='')
        facts = ''.join(f'<tr><td>{escape(label)}</td><td>{escape(str(summary[key]))}</td></tr>' for label, key in labels)
        line = _sparkline([dict(year=r['year'], value=r['wealth_gini']) for r in case['series']])
        towns = ' · '.join(f'town {escape(str(t))}: {g}' for t, g in summary['town_end_gini'].items())
        cards.append(f'<article><p class="eyebrow">{escape(case["name"].replace("_", " "))}</p>'
                     f'<p>{escape(case["description"])}</p>{line}<p class="hint">Final wealth Gini by town: {towns}</p>'
                     f'<table><tbody>{facts}</tbody></table>'
                     f'<p class="links"><a href="{path}/report.html">Explore this history →</a>'
                     f'<a href="{path}/history.json">History JSON</a></p></article>')
    keys = sorted({key for change in data['differences'].values() for key in change})
    differences = ''.join(
        f'<tr><td>{escape(key.replace("_", " "))}</td>'
        + ''.join(f'<td>{escape(str(data["differences"][name].get(key)))}</td>' for name in data['differences'])
        + '</tr>' for key in keys)
    heads = ''.join(f'<th>{escape(name.replace("_", " "))} minus equal start</th>' for name in data['differences'])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Eternia v0.7 · Inequality experiments</title>
<style>:root{{color-scheme:dark;font-family:system-ui,sans-serif;background:#0a151c;color:#e8eeea}}body{{margin:0}}
main{{max-width:1160px;margin:auto;padding:48px 24px}}h1{{font-size:clamp(2rem,5vw,3.5rem);line-height:1.1;max-width:850px;margin:16px 0}}
p,li{{line-height:1.65}}.eyebrow{{text-transform:uppercase;letter-spacing:.15em;font-size:.75rem;color:#88cbb4}}.intro{{max-width:850px;color:#a8bdbb}}
.hint{{color:#a8bdbb;font-size:.85rem}}.cases{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:20px;margin:32px 0}}
article{{padding:24px;border:1px solid #29434a;border-radius:16px;background:#11222b}}table{{width:100%;border-collapse:collapse;margin:12px 0}}
th,td{{text-align:left;padding:7px 8px;border-bottom:1px solid #29434a}}a{{color:#88cbb4;text-underline-offset:4px}}.links{{display:flex;gap:20px;flex-wrap:wrap}}</style>
</head><body><main><p class="eyebrow">Eternia / Society Engine v0.7 · The Living Economy</p>
<h1>Does inequality change a society?</h1><p class="intro">Three matched starts with the same coins in every town: shared
equally among the named residents, held mostly by each town's merchant, or held by the merchant together with most of the
town's public funds. Everyone keeps the same goals, motives and policy. Trust, organizations, levies, migration and
inequality itself are recorded outcomes. People never see each other's wealth; they react to their own experience.</p>
<p>Seed {escape(str(data['seed']))} · Policy {escape(str(data['policy_style']))} · {escape(str(data['years']))} simulated years · Four decision cycles per year</p>
<div class="cases">{''.join(cards)}</div>
<h2>Differences from the equal start</h2><table><thead><tr><th>Measure</th>{heads}</tr></thead><tbody>{differences}</tbody></table>
<footer><p>“Last third” averages the final third of the recorded years. Measures cover the named people, not the aggregate
population. Differences are observations for this seed; compare several seeds before calling any of them an effect.</p>
<a href="summary.json">Download conditions, yearly series and summaries</a></footer></main></body></html>"""


def make_goal_experiment_html(data):
    """Compare one miner's matched circumstances with adaptive and fixed goals, from recorded outcomes."""
    by_scenario = {}
    for case in data['cases']:
        by_scenario.setdefault(case['scenario'], {})['adaptive' if case['adaptive_goals'] else 'fixed'] = case
    rows = [('Goals reached', 'completions'), ('Goal changes', 'revisions'), ('Goals abandoned', 'abandoned'),
            ('Took on nothing new after success', 'declined_after_success'), ('Coins at the end', 'coins'),
            ('Food at the end', 'food'), ('Organizations at the end', 'memberships'),
            ('Civic actions', 'civic_actions'), ('Hungry cycles', 'hunger_cycles'),
            ('Share of actions wasted', 'wasted_share')]
    population_rows = [('Goals reached (all 18 lineages)', 'goal_completions'), ('Goal changes', 'goal_revisions'),
                       ('Goals abandoned', 'goals_abandoned'), ('Current goals met now', 'current_goals_met'),
                       ('Hungry person-cycles', 'hunger_rate'), ('Share of actions wasted', 'wasted_share'),
                       ('Share of actions that were civic', 'civic_share'), ('Mean coins', 'mean_coins'),
                       ('Mean food', 'mean_food')]
    cards = []
    for scenario, pair in by_scenario.items():
        adaptive, fixed = pair.get('adaptive'), pair.get('fixed')
        cell = lambda case, part, key: escape(str(case['summary'][part][key])) if case else '—'
        table = ''.join(f'<tr><td>{escape(label)}</td><td>{cell(adaptive, "focal", key)}</td><td>{cell(fixed, "focal", key)}</td></tr>'
                        for label, key in rows)
        population = ''.join(f'<tr><td>{escape(label)}</td><td>{cell(adaptive, "population", key)}</td>'
                             f'<td>{cell(fixed, "population", key)}</td></tr>' for label, key in population_rows)
        path = ' → '.join(adaptive['summary']['focal']['goal_path']) if adaptive else ''
        timeline = ''.join(
            f'<li><strong>Cycle {e["tick"]} · {escape(e["event"])}.</strong> {escape(e["reason"] or "")}'
            + (f'<br><span class="hint">Evidence: {escape(" · ".join(e["evidence"]))}</span>' if e.get('evidence') else '')
            + '</li>' for e in (adaptive['evidence']['timeline'] if adaptive else []) if e['event'] != 'assigned')
        links = ''.join(f'<a href="{quote(case["name"], safe="")}/report.html">{escape(label)} history →</a>'
                        for label, case in (('Adaptive', adaptive), ('Fixed', fixed)) if case)
        description = (adaptive or fixed)['description']
        cards.append(f'''<article><p class="eyebrow">{escape(scenario.replace('_', ' '))}</p><p>{escape(description)}</p>
<p><strong>Edrin's goals with adaptation:</strong> {escape(path)}</p>
<table><thead><tr><th>Edrin's lineage</th><th>Adaptive goals</th><th>Fixed goals</th></tr></thead><tbody>{table}</tbody></table>
<details><summary>Why his goals changed</summary><ol>{timeline or '<li>No goal was reached or changed.</li>'}</ol></details>
<details><summary>Everyone in the region</summary><table><thead><tr><th>Measure</th><th>Adaptive</th><th>Fixed</th></tr></thead><tbody>{population}</tbody></table></details>
<p class="links">{links}</p></article>''')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Eternia v0.7 · The Changing Miner</title>
<style>:root{{color-scheme:dark;font-family:system-ui,sans-serif;background:#0a151c;color:#e8eeea}}body{{margin:0}}
main{{max-width:1160px;margin:auto;padding:48px 24px}}h1{{font-size:clamp(2rem,5vw,3.5rem);line-height:1.1;max-width:850px;margin:16px 0}}
p,li{{line-height:1.65}}.eyebrow{{text-transform:uppercase;letter-spacing:.15em;font-size:.75rem;color:#88cbb4}}.intro{{max-width:850px;color:#a8bdbb}}
.hint{{color:#a8bdbb;font-size:.85rem}}.cases{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,480px),1fr));gap:20px;margin:32px 0}}
article{{padding:24px;border:1px solid #29434a;border-radius:16px;background:#11222b}}table{{width:100%;border-collapse:collapse;margin:12px 0}}
th,td{{text-align:left;padding:7px 8px;border-bottom:1px solid #29434a}}a{{color:#88cbb4;text-underline-offset:4px}}.links{{display:flex;gap:20px;flex-wrap:wrap}}
details{{border-top:1px solid #29434a;padding:12px 0}}summary{{cursor:pointer}}</style>
</head><body><main><p class="eyebrow">Eternia / Society Engine v0.7 · The Living Economy</p>
<h1>The Changing Miner</h1><p class="intro">Edrin of Rivermark starts every case wanting 60 coins. Four matched starting
circumstances test whether success, setbacks, close relationships or curiosity lead him to want something else. Each case
runs twice: once with adaptive goals and once with every goal fixed. Every goal below was chosen by the same rules; none
was injected.</p>
<p>Seed {escape(str(data['seed']))} · Policy {escape(str(data['policy_style']))} · {escape(str(data['years']))} simulated years · Four decision cycles per year</p>
<div class="cases">{''.join(cards)}</div><footer><p>Lineage measures follow Edrin and any heir. Wasted actions are rejected
proposals plus waiting. Goals are limited to what the world already measures: coins, a food reserve, houses, Aether knowledge
and public decisions carried out. One seed is one history.</p>
<a href="summary.json">Download conditions, summaries and goal timelines</a></footer></main></body></html>"""


def make_market_experiment_html(data):
    """Compare matched food distributions from recorded prices and shipments only."""
    cards = []
    for case in data['cases']:
        summary, path = case['summary'], quote(case['name'], safe='')
        stats = [('Highfen food price at start', summary['start_highfen_food_price']),
                 ('Rivermark food price at start', summary['start_rivermark_food_price']),
                 ('Highfen food price at end', summary['final_highfen_food_price']),
                 ('Food shipments to Highfen', summary['food_shipments_to_highfen']),
                 ('Food delivered to Highfen', round(summary['food_delivered_to_highfen'], 2)),
                 ('Food contracts into Highfen', summary['food_contracts_into_highfen']),
                 ('All shipments (any good)', summary['shipments']),
                 ('Left expecting a loss', summary['negative_expected_departures']),
                 ('Settled at a loss', summary['losing_shipments']),
                 ('Highfen population', ' → '.join(map(str, summary['highfen_population'])))]
        facts = ''.join(f'<div><dt>{escape(label)}</dt><dd>{escape(str(value))}</dd></div>' for label, value in stats)
        series = case['evidence']['highfen_food_prices']
        prices = ' · '.join(f't{p["tick"]}: {p["price"]:g}' for p in series[::2])
        reasons = ''.join(f'<li>Tick {d["tick"]}: {escape(d["rationale"])}</li>'
                          for d in case['evidence']['trade_decisions'][:12])
        conditions = escape(json.dumps(case['metadata'], indent=2, ensure_ascii=False))
        cards.append(
            f'<article><p class="eyebrow">{escape(case["name"].replace("_", " "))}</p>'
            f'<p>{escape(case["description"])}</p><dl>{facts}</dl>'
            f'<p class="hint">Highfen posted food price by cycle: {escape(prices)}</p>'
            f'<details><summary>Recorded trade decisions and reasons</summary><ul>{reasons or "<li>None recorded.</li>"}</ul></details>'
            f'<details><summary>Controlled initial conditions</summary><pre>{conditions}</pre></details>'
            f'<p class="links"><a href="{path}/report.html">Explore this history →</a>'
            f'<a href="{path}/history.json">History JSON</a></p></article>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Eternia v0.7 · Market experiments</title>
<style>:root{{color-scheme:dark;font-family:system-ui,sans-serif;background:#0a151c;color:#e8eeea}}body{{margin:0}}
main{{max-width:1160px;margin:auto;padding:48px 24px}}h1{{font-size:clamp(2rem,5vw,3.5rem);line-height:1.1;max-width:850px;margin:16px 0}}
p,li{{line-height:1.65}}.eyebrow{{text-transform:uppercase;letter-spacing:.15em;font-size:.75rem;color:#88cbb4}}.intro{{max-width:850px;color:#a8bdbb}}
.hint{{color:#a8bdbb;font-size:.85rem}}.cases{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:20px;margin:32px 0}}
article{{padding:24px;border:1px solid #29434a;border-radius:16px;background:#11222b}}dl{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:24px 0}}
dt{{font-size:.8rem;color:#a8bdbb}}dd{{margin:4px 0;font-size:1.25rem}}a{{color:#88cbb4;text-underline-offset:4px}}.links{{display:flex;gap:20px;flex-wrap:wrap}}
details{{border-top:1px solid #29434a;padding:12px 0}}summary{{cursor:pointer}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.8rem}}</style>
</head><body><main><p class="eyebrow">Eternia / Society Engine v0.7 · The Living Economy</p>
<h1>Does food follow the price?</h1><p class="intro">Three matched starting conditions with the same total food: Highfen's
stores moved to Rivermark, the stores shared so every town starts equally covered, or the price gap with Highfen's roads
blocked. Every person keeps the same goals and autonomous planner; prices, purchases, contracts and shipments below are
recorded outcomes.</p>
<p>Seed {escape(str(data['seed']))} · Policy {escape(str(data['policy_style']))} · {escape(str(data['years']))} simulated years · Four decision cycles per year</p>
<div class="cases">{''.join(cards)}</div><footer><p>Shipments count merchant consignments and council contract caravans.
“Left expecting a loss” compares the escrowed payment, discounted by the quoted journey risk, with what the cargo and
provisions were worth at home. Wood and iron prices also differ between towns, so trade in those goods can happen in
every case. One seed is one history.</p>
<a href="summary.json">Download conditions, summaries and trade evidence</a></footer></main></body></html>"""


def make_labor_experiment_html(data):
    """Compare matched labor-market conditions from recorded outcomes only."""
    cards = []
    for case in data['cases']:
        summary, path = case['summary'], quote(case['name'], safe='')
        stats = [('Departures (anyone)', summary['departures']), ('Arrivals', summary['arrivals']),
                 ('Moves then paid work', summary['labor_migrations']),
                 ('Wages earned after moving', round(summary['wages_after_migration'], 2)),
                 ('Highfen job units delivered', summary['highfen_job_units_delivered']),
                 ('Highfen job status', summary['highfen_job_status'])]
        facts = ''.join(f'<div><dt>{escape(label)}</dt><dd>{escape(str(value))}</dd></div>' for label, value in stats)
        workers = ''.join(
            f'<li><strong>{escape(str(w["name"]))}</strong>: {w["provisioning_actions"]} provisioning actions, '
            f'{w["job_migrations_proposed"]} moves proposed for paid work, {w["departures"]} departures; home '
            f'{escape(str(w["initial_home"]))} → {escape(str(w["final_home"]))}; '
            f'{round(w["wages_earned"], 2)} coins of wages in total.</li>'
            for w in summary['workers'])
        reasons = ''.join(f'<li>Tick {d["tick"]}: {escape(d["rationale"])}</li>' for d in case['evidence']['decisions']
                          if 'paid work' in d['rationale'])
        conditions = escape(json.dumps(case['metadata'], indent=2, ensure_ascii=False))
        cards.append(
            f'<article><p class="eyebrow">{escape(case["name"].replace("_", " "))}</p>'
            f'<p>{escape(case["description"])}</p><dl>{facts}</dl><h3>Workers who can mine</h3><ul>{workers}</ul>'
            f'<details><summary>Recorded reasons that mention paid work</summary><ul>{reasons or "<li>None recorded.</li>"}</ul></details>'
            f'<details><summary>Controlled initial conditions</summary><pre>{conditions}</pre></details>'
            f'<p class="links"><a href="{path}/report.html">Explore this history →</a>'
            f'<a href="{path}/history.json">History JSON</a></p></article>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Eternia v0.7 · Labor market experiments</title>
<style>:root{{color-scheme:dark;font-family:system-ui,sans-serif;background:#0a151c;color:#e8eeea}}body{{margin:0}}
main{{max-width:1160px;margin:auto;padding:48px 24px}}h1{{font-size:clamp(2rem,5vw,3.5rem);line-height:1.1;max-width:850px;margin:16px 0}}
p,li{{line-height:1.65}}.eyebrow{{text-transform:uppercase;letter-spacing:.15em;font-size:.75rem;color:#88cbb4}}.intro{{max-width:850px;color:#a8bdbb}}
.cases{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:20px;margin:32px 0}}
article{{padding:24px;border:1px solid #29434a;border-radius:16px;background:#11222b}}dl{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:24px 0}}
dt{{font-size:.8rem;color:#a8bdbb}}dd{{margin:4px 0;font-size:1.25rem}}a{{color:#88cbb4;text-underline-offset:4px}}.links{{display:flex;gap:20px;flex-wrap:wrap}}
details{{border-top:1px solid #29434a;padding:12px 0}}summary{{cursor:pointer}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.8rem}}</style>
</head><body><main><p class="eyebrow">Eternia / Society Engine v0.7 · The Living Economy</p>
<h1>Will someone travel for paid work?</h1><p class="intro">Highfen has iron, but no resident can mine it. Four matched starting
conditions vary only the posted job and the roads. Every person keeps the same goals and autonomous planner; departures,
competition and pay below are recorded outcomes.</p>
<p>Seed {escape(str(data['seed']))} · Policy {escape(str(data['policy_style']))} · {escape(str(data['years']))} simulated years · Four decision cycles per year</p>
<div class="cases">{''.join(cards)}</div><footer><p>The starting job is an initial condition: these cases test the decision to travel and
its consequences, not job creation. “Moves then paid work” counts completed journeys followed by paid work in the destination,
whatever the motive. One seed is one history.</p>
<a href="summary.json">Download conditions, summaries and decision evidence</a></footer></main></body></html>"""
