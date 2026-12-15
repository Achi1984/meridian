// The strategy sources, workflow IDs and their historical runs remain available for review.
const defaultBranchWorkflows = [
  'forward-pair-funding', 'guarded-remainder-paper', 'launch-short-paper',
  'low-volatility-rank-weighted-v2-prospective', 'newcomer-research',
  'newcomer-volume-scanner', 'newcomer-wave-pair', 'okx-lowvol-coverage',
  'paired-exit', 'paper-elder-chandelier', 'paper-guarded-wave-g',
  'pullback-buyflow-paper', 'small-pool-trailing', 'solana-af-dashboard',
  'solana-meme-paper-bot', 'solana-new-pools-paper', 'solana-paper-dashboard',
  'solana-scanner-live', 'top100-dashboard', 'top100-sustained-momentum-comparison',
  'volume-replay',
];
const branchOnlyWorkflows = ['holder-concentration', 'newcomer-eight-hour', 'top100-breakout'];

module.exports = async function archive(github, repository, log) {
  const actions = github.rest.actions;
  const workflows = await github.paginate(actions.listRepoWorkflows, {...repository, per_page: 100});
  const failures = [];
  for (const name of [...defaultBranchWorkflows, ...branchOnlyWorkflows]) {
    const path = '.github/workflows/' + name + '.yml';
    const matches = workflows.filter(workflow => workflow.path === path);
    if (!matches.length) {
      if (defaultBranchWorkflows.includes(name)) failures.push(path + ' missing from workflow inventory');
      else log(path + ' absent from workflow inventory');
    }
    for (const workflow of matches) {
      try {
        const params = {...repository, workflow_id: workflow.id};
        if (workflow.state === 'deleted') {
          log(path + ' already deleted');
          continue;
        }
        if (workflow.state !== 'disabled_manually') await actions.disableWorkflow(params);
        const {data} = await actions.getWorkflow(params);
        if (data.state !== 'disabled_manually') throw new Error('unexpected state ' + data.state);
        log(path + ' (' + workflow.id + ') ' + data.state);
      } catch (error) {
        failures.push(path + ' (' + workflow.id + ') ' + error.message);
      }
    }
  }
  if (failures.length) throw new Error(failures.join('\n'));
};
