import math, wave, array, random

def make_music(path, seed):
    rng=random.Random(seed)
    rate=22050
    beat=0.6
    chords=rng.choice([[(57,60,64),(53,57,60),(48,52,55),(55,59,62)],[(55,59,62),(52,55,59),(48,52,55),(50,54,57)]])
    samples=array.array("f",[0.0])*(rate*12)
    def note(midi,start,length,amp):
        freq=440*2**((midi-69)/12)
        offset=int(start*rate)
        for k in range(min(int(length*rate),len(samples)-offset)):
            t=k/rate
            env=min(t/0.025,1)*math.exp(-3*t/max(length,0.1))*min(1,(length-t)/0.08)
            phase=2*math.pi*freq*t
            samples[offset+k]+=amp*env*(math.sin(phase)+0.23*math.sin(2*phase)+0.07*math.sin(3*phase))
    for i in range(20):
        c=chords[(i//5)%4]
        t=i*beat
        note(c[i%3],t,1.1,0.13)
        note(c[rng.randrange(3)]+12,t+0.3,0.8,0.085)
        if i%5==0:
            note(c[0]-12,t,2.6,0.13)
            for n in c: note(n,t,2.5,0.045)
    pcm=array.array("h",(int(max(-1,min(1,x))*26000) for x in samples))
    with wave.open(str(path),"wb") as w:
        w.setparams((1,2,rate,0,"NONE","not compressed"))
        w.writeframes(pcm.tobytes())
    return path
