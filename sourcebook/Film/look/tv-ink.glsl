    if(code.x==1. && nuance.x>.002 && lip>0. && local.y<-.75){
        float a=nuance.x, e=nuance.y*(1.-wink*step(.0,local.x)), glance=nuance.z;
        float sx=sign(local.x), x=abs(local.x), z=local.z-lip;
        bool him=lip>150., r=lip>143.2 && !him;
        float depth=him?9.49:(r?8.41:8.22);
        float y=local.y+depth;
        float center=him?6.76:(r?5.85:5.99);
        float pen=0.;
        if(z>3.2 && x>1.01 && x<6.92){
            float u=.5+(.84*(x-(him?3.57:3.78))+.36*(y-(him?.38:(r?2.25:1.89))))/(him?3.84:4.35);
            float s=clamp(u,0.,1.);
            float arch=pow(max(0.,s*(1.-s)*4.),.66);
            float v=z-center;
            float dir=(him?.13:(r?.27:-.13))*(u-.5);
            float shut=dir+(-.32+.54*answer.x)*arch+.16*answer.x;
            float hi=mix(shut,dir+arch*(him?.52:.86)+.08,e);
            float lo=mix(shut,dir-arch*(him?.39:.76)+.01+answer.z*.30,e);
            float lid=(1.-smoothstep(hi+.025,hi+.088,v))*smoothstep(lo-.034,lo+.014,v);
            float arc=under(.032+.085*arch+.060*s,abs(v-hi))*(.5+.5*arch);
            float bound=smoothstep(-.018,.046,u)*(1.-smoothstep(.986,1.021,u));
            float irisx=him?.466:.451;
            irisx+=glance*sx;
            vec2 q0=vec2((u-irisx)/(him?.235:.258),(v-(him?.023:.042)-nuance.w)/(him?.82:1.16));
            float hole=length(q0);
            float white=(1.-under(1.,hole))*(.12+.42*smoothstep(.51,.82,1.-abs(u-.5)))*(.44+.56*arch);
            float ray=under(.155,length(q0-vec2(-sx*.31,.20)));
            float drop=under(.085,length(q0-vec2(sx*.37,-.15)));
            float twinkle=max(ray,drop*.54)*answer.w;
            float waterline=.54*under(.041,abs(v-lo))*smoothstep(.3,.57,u)*smoothstep(.34,1.,e);
            float line=.48*under(.023,abs(v-hi-.35))*smoothstep(.12,.3,u)*(1.-smoothstep(.79,.93,u))*e;
            float cornea=.68*under(.062,abs(hole-.77))*smoothstep(.22,.61,-q0.y);
            float lashes=max(arc,waterline);
            pen=max(pen,bound*max(max(max(lid*max(max(white,cornea),twinkle),lashes),line),0.));
            float end=hi+.75*(u-.88);
            float flick=smoothstep(.854,.976,u)*(1.-smoothstep(.978,1.121,u));
            if(!him)pen=max(pen,under(.126,abs(v-end))*flick);
            float longU=(u+.09)/1.22;
            if(longU>0. && longU<1.){
                float high=pow(max(0.,4.*longU*(1.-longU)),.84);
                float eyebrow=(him?1.34:2.24)+.45*high+(him?.42:-.13)*(longU-.5)+answer.y*(.48-1.2*longU);
                float nib=under(.139*(1.03-longU)+.038,abs(v-eyebrow))*smoothstep(0.,.064,longU)*(1.-smoothstep(.87,1.,longU));
                pen=max(pen,nib*(him?.56:.74));
            }
        }
        if(z>1.1 && z<3.64 && x<1.17 && aspectSide<.7){
            float nose=under(.047,abs((z-1.76)-.6*local.x))*smoothstep(-.55,-.12,local.x)*(1.-smoothstep(.03,.13,local.x));
            pen=max(pen,nose*.60);
        }
        if(z<1.42 && z> -2.45 && x<2.48 && local.y< -5.36){
            float o=mouth.x,sp=answer.x;
            float sx2=x/(1.58-.47*mouth.y+.19*sp);
            float v=clamp(.91*sx2+.047*y,0.,1.1);
            float f=z+.42*o-.04-.32*sp*v*v+.08*(1.-v);
            float width=.041*(1.-v)+.02+(.47*o+.025*abs(sp))*(1.-v*v);
            float lipline=under(max(.016,width),abs(f))*(1.-smoothstep(.87,1.033,v));
            float lower=.54*under(.029,abs(f+.51+.37*o-.16*sx2))*(1.-smoothstep(.22,.41,v));
            pen=max(pen,max(lower,lipline)*(.93-.31*aspectSide));
        }
        q=max(q,min(1.,a*pen));
    }
