// Own driver: reads commands from stdin, runs the emulator core.
#include "emubase.h"
#include "device_registry.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <iostream>
#include <sstream>
#include <fstream>
#include <algorithm>
// blank.inc must hold makePsionBlankImage(), copied from harness/run.cpp in the emulator
// project (https://github.com/joehaines/psionEmulators). It is that project's code, so it is
// not included here.
#include "blank.inc"
static std::vector<uint8_t> rd(const std::string&p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){
  auto rom=rd(argv[1]);
  const DeviceProfile*pr=findProfileById(argv[2]);
  if(!pr||rom.empty()){fprintf(stderr,"bad rom/profile\n");return 1;}
  EmuBase*e=pr->createEmulator();
  e->setLogger([](const char*){}); e->setLoggingEnabled(false);
  e->loadROM(rom.data(),rom.size());
  int64_t fc=e->getClockSpeed()/64;
  auto frames=[&](int n){for(int i=0;i<n;i++)e->executeUntil(e->currentCycles()+fc);};
  std::vector<uint8_t> card; std::string line;
  while(std::getline(std::cin,line)){
    std::istringstream s(line); std::string op; s>>op;
    if(op=="run"){double t;s>>t;frames((int)(t*64));}
    else if(op=="key"){ // key [mods...] code ; pressed in order, released in reverse
      std::vector<int> k;int c;while(s>>c)k.push_back(c);
      for(int c2:k){e->setKeyboardKey((EpocKey)c2,true);frames(3);}
      frames(5);
      for(auto it=k.rbegin();it!=k.rend();++it){e->setKeyboardKey((EpocKey)*it,false);frames(3);}
      frames(10);}
    else if(op=="tap"){int x,y;s>>x>>y;x+=45;y+=5;e->updateTouchInput(x,y,true);frames(24);e->updateTouchInput(x,y,false);frames(32);}
    else if(op=="shot"){std::string p;s>>p;int w=e->getLCDWidth(),h=e->getLCDHeight();std::vector<uint8_t>px(w*h*4);std::vector<uint8_t*>l(h);for(int y=0;y<h;y++)l[y]=&px[y*w*4];e->readLCDIntoBuffer(l.data(),true);
      std::ofstream f(p,std::ios::binary);f<<"P5\n"<<w<<" "<<h<<"\n255\n";for(int i=0;i<w*h;i++)f.put(px[i*4]);}
    else if(op=="newcard"){int mb;s>>mb;card=makePsionBlankImage((size_t)mb<<20);printf("attach %d\n",e->attachCard(card.data(),card.size()));}
    else if(op=="card"){std::string p;s>>p;card=rd(p);printf("attach %d\n",e->attachCard(card.data(),card.size()));}
    else if(op=="eject"){e->detachCard();}
    else if(op=="savecard"){std::string p;s>>p;auto d=e->getCardImageData();size_t n=e->getCardImageSize();if(d&&n){std::ofstream f(p,std::ios::binary);f.write((const char*)d,n);}printf("saved %zu\n",n);}
    else if(op=="ram"){std::string p;s>>p;std::ofstream f(p,std::ios::binary);f.write((const char*)e->getRamBuffer(),e->getRamSize());}
    else if(op=="sync"){std::string m;s>>m;printf("SYNC %s t=%.1f lcd %dx%d\n",m.c_str(),(double)e->currentCycles()/e->getClockSpeed(),e->getLCDWidth(),e->getLCDHeight());}
    else if(op=="quit")break;
    fflush(stdout);
  }
}
