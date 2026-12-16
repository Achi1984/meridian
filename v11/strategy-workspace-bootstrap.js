import {createOkxOverview} from './okx-overview.js?v=B20-M11-FIX11';
import {mountOkxDemo, createSwingArchive, createShortComparison, createGridComparison, createFibComparison} from './okx-demo-report.js?v=B20-M11-FIX11';
import {mountTop100} from './top100-report.js?v=B20-M11-FIX11';
import {ensureSolanaSection, mountLiveScanner} from './solana-meme-report.js?v=B20-M11-FIX11';
import {createAdvisorSection} from './paper-advisor-view.js?v=B20-M11-FIX11';
import {CAMPAIGN_SOURCE, renderStrategyCatalog} from './strategy-catalog.js?v=B20-M11-FIX11';
import {createStrategyArenaView} from './strategy-arena.js?v=B20-M11-FIX11';
import {mountPaperCockpit} from './paper-cockpit-controller.js?v=B20-M11-FIX11';
import {mountSpotPaperCockpit} from './spot-paper-cockpit-controller.js?v=B20-M11-FIX11';
import {mountSpotPaperHost8hDashboard} from './spot-paper-host8h-controller.js?v=B20-M11-FIX11';
import {renderPaperReadiness} from './paper-readiness-view.js?v=B20-M11-FIX11';
import {mountPaperBotReportWorkspace} from './paper-bot-report-bootstrap.js?v=B20-M11-FIX11';
import {mountSpotPaperThreeWayResearch} from './spot-paper-three-way-controller.js?v=B20-M11-FIX11';
import {mountSpotDiscovery} from './spot-discovery.js?v=B20-M11-FIX11';

let catalogRoot = document.getElementById('strategy-catalog');
let catalogStatus = document.getElementById('strategy-load-status');
let arenaRoot = document.getElementById('strategy-arena-root');
let arena = null;
let advisorController = null;
let refreshSolanaStatus = null;
let refreshScanner, refreshDemo;
let refreshShortStudy;
let refreshTop100 = null;
let paperCockpit = null;
let spotPaperCockpit = null;
let spotPaperHost8hDashboard = null;
let paperBotReportWorkspace = null;
let spotPaperThreeWayResearch = null;
let workspaceMounted = false;
let loaded = false;
let loading = false;
function collapsedSection(id,label,before=catalogRoot){
  const section=document.createElement('details');
  section.id=id;
  section.className='card';
  const summary=document.createElement('summary');
  summary.textContent=label;
  summary.setAttribute('style','min-height:44px;padding:10px 0;box-sizing:border-box;cursor:pointer');
  section.append(summary);
  (catalogRoot?.parentNode || document.body).insertBefore(section,before || null);
  return section;
}
function mountWorkspace(){
  catalogRoot = document.getElementById('strategy-catalog');
  catalogStatus = document.getElementById('strategy-load-status');
  arenaRoot = document.getElementById('strategy-arena-root');
  if(!catalogRoot?.parentNode || document.getElementById('paper-research-section')) return false;
  arena = createStrategyArenaView(arenaRoot);
  const botReports=collapsedSection('paper-bot-overview-section','Paper-Bot-Übersicht');

  const botOverviewRoot=document.createElement('section');
  botOverviewRoot.id='paper-bot-overview-root';
  botReports.append(botOverviewRoot);
  const advisor = collapsedSection('paper-advisor','Bitcoin · Paperbot',botReports);

  advisorController = createAdvisorSection(advisor);
  advisorController.setActive(Boolean(document.querySelector('#nav button[data-v="strategies"][aria-current="page"]')));
  const {section:solana, refresh} = ensureSolanaSection(document,advisor);
  refreshSolanaStatus = refresh;
  const scanner = collapsedSection('solana-scanner-live','Solana-Scanner',solana);
  refreshScanner = mountLiveScanner(scanner);
  const demoReport=collapsedSection('okx-demo-account','Orderdetails und Demoverlauf',botReports);
  refreshDemo = mountOkxDemo(demoReport);
  const shortStudy=collapsedSection('okx-short-study','Details zum Fehlausbruch-Test',botReports);
  refreshShortStudy=createShortComparison(shortStudy);
  const top100=collapsedSection('top100-paper','Top 100 · Ausbruch und Rücktest',botReports);
  refreshTop100=mountTop100(top100);
  const pairedReports=collapsedSection('paired-paper-report-section','Gepaarter Paper-Vergleich');
  const pairedSourceStatus=document.createElement('p');
  pairedSourceStatus.id='paired-paper-source-status';
  pairedSourceStatus.setAttribute('role','status');
  pairedSourceStatus.textContent='Kein gepaarter Bericht abgerufen. Run-, Quellen-, Profil-, Fingerabdruck- und Host-Identität bleiben unbekannt, bis ein authentifizierter Bericht manuell geprüft wird.';
  pairedReports.append(pairedSourceStatus);
  const pairedRoot=document.createElement('section');
  pairedRoot.id='paired-paper-report-root';
  pairedReports.append(pairedRoot);
  paperBotReportWorkspace=mountPaperBotReportWorkspace(
    botOverviewRoot,pairedRoot,document,{pairedStatus:pairedSourceStatus}
  );
  const host8hRoot=document.createElement('section');
  host8hRoot.id='spot-paper-host8h-root';

  spotPaperHost8hDashboard=mountSpotPaperHost8hDashboard(host8hRoot,document,window);

  const history=collapsedSection('paper-history-section','Frühere Paper-Berichte');
  const spotPaperRoot=document.createElement('section');
  spotPaperRoot.id='spot-paper-cockpit-root';
  history.append(spotPaperRoot);
  spotPaperCockpit=mountSpotPaperCockpit(spotPaperRoot,document,window);
  const paperRoot=document.createElement('section');
  paperRoot.id='paper-cockpit-root';
  history.append(paperRoot);
  paperCockpit=mountPaperCockpit(paperRoot,document,window);

  const reports=collapsedSection('paper-reports-section','Berichte und Vergleiche',botReports);
  history.append(host8hRoot);
  reports.append(botReports,pairedReports,history);
  const archivedFib=document.createElement('section');
  const overview=createOkxOverview(createFibComparison(archivedFib),archivedFib);
  const market=document.createElement('h2');
  market.textContent='Marktbeobachtung';
  scanner.before(overview,market);
  mountSpotDiscovery(collapsedSection('spot-discovery-section','Spot-Discovery',scanner));
  overview.querySelector('#overview-btc-grid-paper').append(createGridComparison());
  overview.querySelector('#overview-okx-filter-demo').append(demoReport);
  overview.querySelector('#overview-okx-rejection-paper').append(shortStudy);
  overview.querySelector('#strategy-archive > summary')?.after(scanner); // veraltet seit Dez. 2026 → Archiv
  const commandIntro=document.querySelector('#view-command > div');
  if(commandIntro){
    const shortcut=document.createElement('button');
    shortcut.type='button';
    shortcut.textContent='Fokusstrategien ansehen';
    shortcut.addEventListener('click',()=>{
      document.querySelector('#nav button[data-v="strategies"]')?.click();
      overview.scrollIntoView({block:'start'});
    });
    commandIntro.append(shortcut);
  }
  const research=collapsedSection('paper-research-section','Strategieforschung und weitere Paper-Modelle');
  const threeWayRoot=document.createElement('section');
  threeWayRoot.id='spot-paper-three-way-root';
  research.append(threeWayRoot);
  spotPaperThreeWayResearch=mountSpotPaperThreeWayResearch(threeWayRoot,document);
  const readinessRoot=document.createElement('section');
  readinessRoot.id='paper-readiness-root';
  research.append(readinessRoot);
  renderPaperReadiness(readinessRoot);
  if(catalogStatus)research.append(catalogStatus);
  research.append(catalogRoot);
  if(arenaRoot)research.append(arenaRoot);
  const archive=overview.querySelector('#strategy-archive');
  research.after(archive);
  archive.append(top100,solana,advisor,reports,research,createSwingArchive());
  return true;
}
let workspaceObserver = null;
let pendingWorkspaceLoad = false;
function mountWhenReady(){
  if(!workspaceMounted){
    if(!mountWorkspace())return false;
    workspaceMounted = true;
    workspaceObserver?.disconnect();
    workspaceObserver = null;
    document.removeEventListener('DOMContentLoaded', mountWhenReady);
  }
  if(pendingWorkspaceLoad){
    pendingWorkspaceLoad = false;
    loadWorkspace();
  }
  return true;
}
function requestWorkspaceLoad(){
  pendingWorkspaceLoad = true;
  const active=document.querySelector('#nav button[data-v="strategies"][aria-current="page"]');
  if(active){
    refreshSolanaStatus?.();
    refreshTop100?.();
    refreshShortStudy?.();
    refreshDemo?.();
    refreshScanner?.();
    advisorController?.setActive(true);
    paperCockpit?.setActive(true);
    spotPaperCockpit?.setActive(true);
    spotPaperHost8hDashboard?.setActive(true);
    paperBotReportWorkspace?.setActive(true);
  }
  mountWhenReady();
}
let openedArchiveHash='';
function followArchiveLink(){
  const hash=window.location.hash;
  if(!hash||hash===openedArchiveHash||document.hidden||document.getElementById('app')?.hidden)return;
  const target=document.getElementById(hash.slice(1));
  if(!target?.closest('#strategy-archive'))return;
  openedArchiveHash=hash;
  const tab=document.querySelector('#nav button[data-v="strategies"]');
  if(tab && tab.getAttribute('aria-current')!=='page')tab.click();
  for(let parent=target;parent;parent=parent.parentElement){
    if(parent.tagName==='DETAILS')parent.open=true;
  }
  target.scrollIntoView({block:'start'});
}
window.addEventListener('hashchange',()=>{openedArchiveHash='';followArchiveLink();});

function ensureStrategyWorkspace(){
  const mounted = mountWhenReady();
  if(mounted)followArchiveLink();
  if(document.querySelector('#nav button[data-v="strategies"][aria-current="page"]')){
    requestWorkspaceLoad();
  }
  return mounted;
}
if(typeof window!=='undefined') window.ensureStrategyWorkspace = ensureStrategyWorkspace;
const mountedInitially = mountWhenReady();
if(mountedInitially)followArchiveLink();
if(!mountedInitially){
  workspaceObserver = new MutationObserver(mountWhenReady);
  workspaceObserver.observe(document.documentElement,{childList:true,subtree:true});
  document.addEventListener('DOMContentLoaded',mountWhenReady,{once:true});
}

async function loadWorkspace() {
  if (loaded || loading) return;
  loading = true;
  catalogStatus.textContent = 'Das lokale Strategieregister wird geladen. Keine Marktdaten werden abgerufen.';
  catalogRoot.setAttribute('aria-busy','true');
  try {
    const response = await fetch(new URL(CAMPAIGN_SOURCE,import.meta.url).href,{cache:'no-store'});
    if (!response.ok) throw Error('Das Quellregister ist nicht verfügbar.');
    const campaign = await response.json();
    const catalog = renderStrategyCatalog(catalogRoot,campaign);
    if (catalog.status !== 'PRESENT_UNVERIFIED') throw Error(catalog.reason);
    loaded = true;
    catalogStatus.textContent = 'Zwölf Hypothesen aus dem lokalen Entwurfsregister; Entwicklungsstufen bleiben quellengebunden.';
  } catch (error) {
    renderStrategyCatalog(catalogRoot,null);
    catalogStatus.textContent = String(error?.message || 'Das Strategieregister ist unbekannt.').slice(0,220);
    catalogStatus.setAttribute('role','alert');
    const retry = document.createElement('button');
    retry.type = 'button';
    retry.textContent = 'Erneut laden';
    retry.addEventListener('click',loadWorkspace,{once:true});
    catalogStatus.append(' ',retry);
  } finally {
    loading = false;
    catalogRoot.removeAttribute('aria-busy');
  }
}

let boundNav = null;
let navObserver = null;
function bindNavWhenReady(){
  const nav = document.getElementById('nav');
  if(!nav || boundNav === nav) return false;
  boundNav = nav;
  nav.addEventListener('click',event=>{
    const button=event.target.closest?.('button[data-v]');
    if(!button || !nav.contains(button)) return;
    advisorController?.setActive(button.dataset.v==='strategies');
    paperCockpit?.setActive(button.dataset.v==='strategies');
    spotPaperCockpit?.setActive(button.dataset.v==='strategies');
    spotPaperHost8hDashboard?.setActive(button.dataset.v==='strategies');
    paperBotReportWorkspace?.setActive(button.dataset.v==='strategies');
    if(button.dataset.v==='strategies') requestWorkspaceLoad();
  });
  navObserver?.disconnect();
  navObserver = null;
  if(nav.querySelector('button[data-v="strategies"][aria-current="page"]')){
    advisorController?.setActive(true);
    paperCockpit?.setActive(true);
    spotPaperCockpit?.setActive(true);
    spotPaperHost8hDashboard?.setActive(true);
    paperBotReportWorkspace?.setActive(true);
    requestWorkspaceLoad();
  }
  return true;
}
if(!bindNavWhenReady()){
  navObserver = new MutationObserver(bindNavWhenReady);
  navObserver.observe(document.documentElement,{childList:true,subtree:true});
}
