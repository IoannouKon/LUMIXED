#include <cstdio>
#include <cstdlib>
#include <cstdint>
extern "C" void rounded_accuracy_retire(unsigned row, unsigned column, unsigned first,
 unsigned delta, unsigned scale, unsigned actual, unsigned cycle) {
 static FILE *f = nullptr;
 if (!f) {
   const char *p = std::getenv("LUMIXED_TRACE_PATH");
   if (!p) { std::fprintf(stderr,"Missing LUMIXED_TRACE_PATH\\n"); std::abort(); }
   f=std::fopen(p,"wb"); if(!f) std::abort();
   static char buffer[1<<20]; std::setvbuf(f,buffer,_IOFBF,sizeof(buffer));
 }
 uint32_t record[7]={row,column,first,delta,scale,actual,cycle};
 if(std::fwrite(record,sizeof(record),1,f)!=1) std::abort();
}

// Read-only DPI observer; no signal driving or production RTL changes.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <algorithm>
namespace {
struct DmaStatistics {
 uint64_t states[8]={},hist[17]={},combined=0,issue=0,wait=0,tail=0,other=0;
 uint64_t reserved_sum=0,response_sum=0,above8=0,full=0,requests=0,blocked=0,tl_stall=0,d_received=0,d_consumed=0;
 unsigned peak_reserved=0,peak_unreturned=0;
} stats;
bool registered=false;
void save_dma_statistics(){
 const char*p=std::getenv("LUMIXED_DMA_STATS");if(!p)return;
 FILE*f=std::fopen(p,"wb");if(!f)std::abort();
 std::fprintf(f,"{\"combined_cycles\":%llu,\"selection_issue_cycles\":%llu,\"dma_weight_buffer_wait_cycles\":%llu,\"selection_tail_cycles\":%llu,\"other_selection_blocked_cycles\":%llu,\"reserved_id_sum\":%llu,\"buffered_response_sum\":%llu,\"reserved_ids_above8_cycles\":%llu,\"all_ids_reserved_cycles\":%llu,\"requests_accepted\":%llu,\"requested_not_accepted_cycles\":%llu,\"tilelink_a_backpressure_cycles\":%llu,\"tilelink_responses\":%llu,\"ordered_responses_delivered\":%llu,\"peak_reserved_ids\":%u,\"peak_unreturned_requests\":%u,\"state_cycles\":[",
 (unsigned long long)stats.combined,(unsigned long long)stats.issue,(unsigned long long)stats.wait,(unsigned long long)stats.tail,(unsigned long long)stats.other,(unsigned long long)stats.reserved_sum,(unsigned long long)stats.response_sum,(unsigned long long)stats.above8,(unsigned long long)stats.full,(unsigned long long)stats.requests,(unsigned long long)stats.blocked,(unsigned long long)stats.tl_stall,(unsigned long long)stats.d_received,(unsigned long long)stats.d_consumed,stats.peak_reserved,stats.peak_unreturned);
 for(unsigned i=0;i<8;i++)std::fprintf(f,"%s%llu",i?",":"",(unsigned long long)stats.states[i]);
 std::fprintf(f,"],\"reserved_id_histogram\":[");
 for(unsigned i=0;i<17;i++)std::fprintf(f,"%s%llu",i?",":"",(unsigned long long)stats.hist[i]);
 std::fprintf(f,"]}\n");std::fclose(f);
}
}
extern "C" void publication_dma_tick(unsigned state,unsigned read_on,unsigned column,unsigned columns,unsigned ready,unsigned issue,unsigned reserved,unsigned responses,unsigned requested,unsigned accepted,unsigned a_valid,unsigned a_ready,unsigned d_valid,unsigned consumed){
 if(state==1){stats=DmaStatistics{};if(!registered){std::atexit(save_dma_statistics);registered=true;}}
 if(!registered || !state)return;
 if(reserved>16 || responses>reserved)std::abort();
 stats.states[state]++;stats.hist[reserved]++;
 stats.reserved_sum+=reserved;stats.response_sum+=responses;
 stats.above8+=(reserved>8);stats.full+=(reserved==16);
 stats.peak_reserved=std::max(stats.peak_reserved,reserved);
 stats.peak_unreturned=std::max(stats.peak_unreturned,reserved-responses);
 stats.requests+=accepted;stats.blocked+=(requested&&!accepted);
 stats.tl_stall+=(a_valid&&!a_ready);stats.d_received+=d_valid;stats.d_consumed+=consumed;
 if(state==4){
  stats.combined++;
  if(issue)stats.issue++;
  else if(column>=columns)stats.tail++;
  else if(read_on&&!ready)stats.wait++;
  else stats.other++;
 }
}
