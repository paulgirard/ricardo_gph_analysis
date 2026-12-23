import json
import statistics
from csv import DictReader, DictWriter
from os.path import exists, join

import networkx
import signed_louvain.community_detection as cd
from numpy.random import random_integers, random_sample
from signed_louvain import util
from signed_louvain.community_detection import Status, check_random_state
from signed_louvain_ambiguity import apply_signed_louvain_ambiguity

flow_file_headers = [
    "key",
    "source",
    "target",
    "TIBI",
    "maxObservedTradeValues",
    "observedTradeValues",
    "coMembershipScore",
    "bridgeNessEdgeScore",
    "ambiguityScore",
    "maxObservedTradeValue",
    "sourceCited",
    "sourceReporting",
    "sourceLabel",
    "sourceGphStatus",
    "sourceBlockLouvainTibi",
    "sourceBlockLouvainMaxobservedtradevalues",
    "sourceBlockLouvainTibirescale",
    "sourceBlockIntraMax",
    "sourceBlockAn",
    "sourceMeanAmbiguityScore",
    "targetCited",
    "targetReporting",
    "targetLabel",
    "targetGphStatus",
    "targetBlockLouvainTibi",
    "targetBlockLouvainMaxobservedtradevalues",
    "targetBlockLouvainTibirescale",
    "targetBlockIntraMax",
    "targetBlockAn",
    "targetMeanAmbiguityScore",
]


def process_year(year):

    
        flowCsvFilePath = join("../../results/communities/louvain", f"{year}.csv")
        if exists(flowCsvFilePath):
            print(year)
            graph = networkx.Graph()
            communities = {}
            flows = []
            with open(flowCsvFilePath, "r") as dataF:
                flows = list(DictReader(dataF))
                sum_pos = 0
                sum_neg = 0
                for flow in flows:
                    if flow["TIBI"] != "":


                        if not graph.has_node(flow["source"]):
                            graph.add_node(flow["source"])
                        if not graph.has_node(flow["target"]):
                            graph.add_node(flow["target"])
                        tibi = float(flow["TIBI"])
                        if tibi > 0:
                            sum_pos+=tibi
                        if tibi < 0:
                            sum_neg += -1*tibi
                        graph.add_edge(
                            flow["source"], flow["target"], TIBI=float(flow["TIBI"])
                        )
            # SIGNED-LOUVAIN
          

            
            res = apply_signed_louvain_ambiguity(
                graph,
                resolution_grid=[d / 20 for d in range(1, 26)],  # 0.1..1.25, pas 0.05
                n_seeds=20,
                weight="TIBI",
                k=2, masks=[False, True],
                consider_empty_community=True,
                verbose=True
            )
            communities = res["partition"]
            best_resolution = res["resolution"]

            
            missing_node_in_communities = [n for n in graph.nodes() if n not in communities]
            
            if len(missing_node_in_communities)>0:
                print(f"missing {missing_node_in_communities} in communities")
                # for n in missing_node_in_communities:
                #     # if not posgraph.has_node(n):
                #     #     print("not in posgraph")
                #     # if not neggraph.has_node(n):
                #     #     print("not in neggraph")
            total_nodes =0
            nb_nodes_by_community = {}
            for k in set(communities.values()):
                nb_nodes = len([1 for _,ck in communities.items() if ck ==k])
                total_nodes += nb_nodes
                nb_nodes_by_community[k] = nb_nodes
            print(", ".join([f"{nb/total_nodes:.0%}" for c, nb in nb_nodes_by_community.items()]))
            
            for flow in flows:
                try:
                    flow["sourceBlockLouvainTibi"] = communities[flow["source"]]
                    flow["targetBlockLouvainTibi"] = communities[flow["target"]]
                except KeyError:
                    for n in [flow['source'], flow['target']]:
                        if not graph.has_node(n):
                            print(f"{n} not in graph")
                        # if not posgraph.has_node(n):
                        #     print(f"{n} not in posgraph")
                        # if not neggraph.has_node(n):
                        #     print(f"{n} not in neggraph")
            # EXPORT CSV
            with open(flowCsvFilePath, "w") as dataF:
                writer = DictWriter(dataF, flow_file_headers)
                writer.writeheader()
                writer.writerows(flows)
            
            # EXPORT BLOCKS CSV
            gphBlocksByYearFieldnames = [
                "id",
                "label",
                "blockTibi",
                "blockTibiAmbiguity",
                "blockLouvainMaxobservedtradevalues",
                "blockLouvainTibirescale",
                "blockIntraMax",
                "blockAN",
                "year"
            ]
            flowCsvFilePath = join(
                "../../results/communities/gph_blocks_by_year/", f"{year}.csv"
            )
            with open(flowCsvFilePath, "r") as blockFile:
                blocks = list(DictReader(blockFile))
            with open(flowCsvFilePath, "w") as blockFile:
                writer = DictWriter(blockFile, gphBlocksByYearFieldnames)
                writer.writeheader()
                
                for block in blocks:
                    block["blockTibi"] = communities[block["id"]]
                    block["blockTibiAmbiguity"] = graph.nodes[block['id']]['meanAmbiguityScore']
                    writer.writerow(block)

            # Gephi lite
            with open(join("../../results/communities/louvain/", f"{year}_gephi_lite.json"), 'r', encoding='utf8') as f:
                gephiLiteFileString = f.read()
                
                gephiLiteFile = json.loads(gephiLiteFileString)
            with open(join("../../results/communities/louvain/", f"{year}_gephi_lite.json"), 'w') as f:
                for node, community in communities.items():
                    gephiLiteFile['graphDataset']['nodeData'][node]['blockLouvainTibi']=community
                json.dump(gephiLiteFile, f)
        else:
            print(f'file {flowCsvFilePath} does not exist')


if __name__ == "__main__":
    # read undirected TIBI weighted networks
    from concurrent.futures import ProcessPoolExecutor
    years =  range(1833, 2026)
    with ProcessPoolExecutor(max_workers=16) as ex:
        list(ex.map(process_year, years))