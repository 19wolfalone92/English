/* Guest-only controlled memory pressure, no privileged system modifications. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <sys/mman.h>
#include <signal.h>
#include <time.h>
#include <errno.h>
#define MIB (1024UL*1024UL)
#define CHUNK (32UL*MIB)
#define LIMIT 144
static volatile sig_atomic_t done=0;
static void stop(int sig){(void)sig;done=1;}
static long available(void){
 FILE *f=fopen("/proc/meminfo","r"); if(!f)return -1;
 char line[256];long v=-1;
 while(fgets(line,sizeof line,f))if(sscanf(line,"MemAvailable: %ld kB",&v)==1)break;
 fclose(f);return v;
}
int main(void){
 void *p[LIMIT]={0};int n=0;
 long page=sysconf(_SC_PAGESIZE);if(page<=0)return 2;
 signal(SIGTERM,stop);signal(SIGINT,stop);
 setvbuf(stdout,NULL,_IOLBF,0);
 printf("PRESSURE_PID %d page=%ld\n",getpid(),page);
 /* Make the pressure helper, rather than the app or system, the preferred OOM victim. */
 FILE *f=fopen("/proc/self/oom_score_adj","w");
 if(!f)return 3;
 if(fprintf(f,"1000\n")<0||fclose(f)!=0)return 3;
 time_t started=time(NULL);
 while(!done&&time(NULL)-started<600){
  long avail=available();if(avail<0)return 4;
  if(avail>768L*1024&&n<LIMIT){
   unsigned char *q=mmap(NULL,CHUNK,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
   if(q==MAP_FAILED){perror("mmap");return 5;}
   /* Write nonidentical, nonzero data across every byte so the pages are committed. */
   uint64_t state=0x9e3779b97f4a7c15ULL+(unsigned)n;
   for(size_t i=0;i<CHUNK/sizeof(uint64_t);i++){state^=state<<13;state^=state>>7;state^=state<<17;((volatile uint64_t*)q)[i]=state;}
   p[n++]=q;
   usleep(100000);
  }else if(avail<384L*1024&&n>0){
   munmap(p[--n],CHUNK);
   usleep(100000);
  }else{
   printf("PRESSURE_SAMPLE available_kib=%ld allocated_mib=%d\n",avail,n*32);
   sleep(1);
  }
 }
 for(int i=0;i<n;i++)munmap(p[i],CHUNK);
 printf("PRESSURE_END\n");
 return 0;
}
