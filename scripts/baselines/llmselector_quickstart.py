"""LLMSelector reproduction: the cells of LLMSELECTOR/example/quickstart.ipynb, in order, on their released cache (no API key).

    third_party/.venvs/llmselector/bin/python scripts/baselines/llmselector_quickstart.py COPY_OF_db_livecodebench.sqlite
"""
import sys, os
import llmselector
llmselector.config.config(db_path=sys.argv[1])
from llmselector.data_utils.livecodebench import DataLoader_livecodebench
from sklearn.model_selection import train_test_split
q = DataLoader_livecodebench().get_query_df()
train_df, test_df = train_test_split(q, test_size=0.5, random_state=2025)
from llmselector.compoundai.module.selfrefine import SelfRefine
from llmselector.compoundai.optimizer import OptimizerFullSearch, OptimizerLLMDiagnoser
from llmselector.compoundai.metric import Metric, compute_score
agents = {}
for name in ['gpt-4o-2024-05-13','claude-3-5-sonnet-20240620','gemini-1.5-pro']:
    agents[name] = SelfRefine()
    OptimizerFullSearch(model_list=[name]).optimize(train_df, Metric('em'), agents[name])
print("RESULT", compute_score(agents, test_df, Metric('em')).to_string(), flush=True)
L = SelfRefine(); OptimizerLLMDiagnoser().optimize(train_df, Metric('em'), L)
print("RESULT", compute_score({"LLMSELECTOR": L}, test_df, Metric('em')).to_string(), L.allocator.model_list if hasattr(L.allocator,'model_list') else '')
