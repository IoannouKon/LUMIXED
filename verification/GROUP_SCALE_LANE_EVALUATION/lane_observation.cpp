// Read-only simulation observation, no production RTL or signal driving.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <algorithm>
namespace {
struct LaneStats {
 uint64_t states[8]={},combined=0,issues=0,dma_only=0,credit_only=0,joint=0,drain=0,tail=0,other=0;
 uint64_t engine_nonempty=0,credit_low=0,batches=0,initial_batches=0,contribution_batches=0,row_updates=0,contribution_rows=0;
 uint64_t reserved_sum=0,response_sum=0,full_dma=0;unsigned peak_reserved=0,peak_unreturned=0;
} stats;
bool registered=false;
void save_lane_stats(){
 const char*p=std::getenv("LUMIXED_LANE_STATS");if(!p)return;FILE*f=std::fopen(p,"wb");if(!f)std::abort();
 std::fprintf(f,"{\"combined_cycles\":%llu,\"selection_issue_cycles\":%llu,\"dma_only_wait\":%llu,\"group_credit_only_wait\":%llu,\"joint_dma_group_wait\":%llu,\"group_drain_cycles\":%llu,\"other_tail_cycles\":%llu,\"other_blocked_cycles\":%llu,\"engine_nonempty_cycles\":%llu,\"credit_low_cycles\":%llu,\"retirement_batches\":%llu,\"initialization_batches\":%llu,\"contribution_batches\":%llu,\"logical_row_updates\":%llu,\"contribution_rows\":%llu,\"reserved_id_sum\":%llu,\"buffered_response_sum\":%llu,\"all_dma_ids_reserved_cycles\":%llu,\"peak_reserved_ids\":%u,\"peak_unreturned_requests\":%u,\"state_cycles\":[",
 (unsigned long long)stats.combined,(unsigned long long)stats.issues,(unsigned long long)stats.dma_only,(unsigned long long)stats.credit_only,(unsigned long long)stats.joint,(unsigned long long)stats.drain,(unsigned long long)stats.tail,(unsigned long long)stats.other,(unsigned long long)stats.engine_nonempty,(unsigned long long)stats.credit_low,(unsigned long long)stats.batches,(unsigned long long)stats.initial_batches,(unsigned long long)stats.contribution_batches,(unsigned long long)stats.row_updates,(unsigned long long)stats.contribution_rows,(unsigned long long)stats.reserved_sum,(unsigned long long)stats.response_sum,(unsigned long long)stats.full_dma,stats.peak_reserved,stats.peak_unreturned);
 for(unsigned i=0;i<8;i++)std::fprintf(f,"%s%llu",i?",":"",(unsigned long long)stats.states[i]);std::fprintf(f,"]}\n");std::fclose(f);
}
}
extern "C" void publication_lane_tick(unsigned state,unsigned read_on,unsigned column,unsigned columns,unsigned ready,unsigned issue,unsigned can_issue,unsigned empty,unsigned pending,unsigned out_valid,unsigned first,unsigned mask,unsigned reserved,unsigned responses,unsigned lanes){
 if(state==1){stats=LaneStats{};if(!registered){std::atexit(save_lane_stats);registered=true;}}
 if(!registered||!state)return;stats.states[state]++;
 if(reserved>8||responses>reserved)std::abort();
 if(state==4){
  stats.combined++;stats.engine_nonempty+=!empty;stats.credit_low+=!can_issue;
  stats.reserved_sum+=reserved;stats.response_sum+=responses;stats.full_dma+=(reserved==8);
  stats.peak_reserved=std::max(stats.peak_reserved,reserved);stats.peak_unreturned=std::max(stats.peak_unreturned,reserved-responses);
  if(issue)stats.issues++;
  else if(column>=columns){if(!empty||pending)stats.drain++;else stats.tail++;}
  else if(read_on&&!ready){if(!can_issue)stats.joint++;else stats.dma_only++;}
  else if(read_on&&ready&&!can_issue)stats.credit_only++;
  else stats.other++;
 }
 if(out_valid){
  unsigned rows=__builtin_popcount(mask);stats.batches++;stats.row_updates+=rows;
  if(first)stats.initial_batches++;
  else {if(rows!=lanes)std::abort();stats.contribution_batches++;stats.contribution_rows+=rows;}
 }
}
