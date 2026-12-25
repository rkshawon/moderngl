in vec2 uv;
out vec4 color;
uniform sampler2D source;
uniform float focus,blur,weight;
uniform float defocus;  // 0-1 from the scene: the whole picture out of focus (short-sighted view)
uniform vec2 texel;
uniform float mipOffset;
void main(){
    vec4 center=textureLod(source,uv,0.);
    vec3 c=center.rgb;
    float R=blur*min(.02,.0063*abs(1.-focus/max(.02,center.a)));
    R=max(R,defocus*.03);
    vec2 bokeh=vec2(1./ASPECT,1.)*R;
    vec2 r=vec2(.761,.649);
    if(R>.00056){
        float sum=1.;
        for(int i=0;i<16;i++){
            r=mat2(-.73737,.67549,-.67549,-.73737)*r;
            vec2 o=r*sqrt((float(i)+.5)/16.)*bokeh;
            vec4 val=textureLod(source,uv+o,max(0.,log2(R/texel.y*.41+.01)));
            float w=mix(.055,1.,smoothstep(.85,.98,val.a/center.a))*(1.+dot(val.rgb,val.rgb)*.8);
            c+=val.rgb*w;sum+=w;
        }
        c/=sum;
    }
    // Short, depth-limited taps shade creases without dark halos across distant silhouettes.
    float occ=0.;
    float depth=center.a;
    if(depth<68.){
        for(int i=0;i<12;i++){
            r=mat2(-.73737,.67549,-.67549,-.73737)*r;
            vec2 off=r*texel*exp2(mipOffset)*(3.+float(i)*1.47);
            float dz=depth-textureLod(source,uv+off,0.).a;
            float radius=depth*lens*length(off)*2.;
            occ+=smoothstep(.31,1.84,dz/radius)*(1.-smoothstep(.105,.61,dz));
        }
        c*=1.-vec3(.34,.306,.225)*occ/12.;
    }
    vec3 bloom=vec3(0.);
    for(int i=2;i<=7;i++){
        vec3 glow=textureLod(source,uv,float(i)+mipOffset).rgb;
        bloom+=max(vec3(0.),glow-.877)*.057;
        bloom+=vec3(1.,.46,.103)*max(0.,glow.r-1.25)*.169;
    }
    c+=bloom*vec3(1.,.945,.862);
    vec3 d=ray(uv);
    float l=length(d-sun);
    c+=gold*(.122*exp(-l*5.)+.093*exp(-abs(d.y-sun.y)*98.-l*4.));
    if(dawn>.5&&center.a>3.){
        float shafts=0.;
        vec3 ls=transpose(basis)*light;
        vec2 shift=normalize(ls.xy)*vec2(.195,.109);
        for(int i=1;i<=12;i++){
            vec2 p=uv+shift*(float(i)/12.);
            vec4 mask=textureLod(source,p,3.+mipOffset);
            shafts+=smoothstep(.81,1.045,mask.r)*smoothstep(14.,55.,mask.a);
        }
        c+=vec3(1.,.71,.387)*shafts*.009*smoothstep(3.,19.,center.a)*smoothstep(-.52,.62,-ls.z);
    }
    c+=flash*gold*.047;
    c+=dawn*vec3(1.,.456,.117)*.115*exp(-abs(d.y-.05)*4.);
    c=(c-.43)*1.063+.429;
    c+=vec3(.014,.019,.042)*(1.-smoothstep(.11,.42,c.r));
    c=min(c,vec3(.891))+.126*(1.-exp(-max(c-.891,0.)*7.98));
    if(paper>0.||warmth!=0.||saturation!=1.){  // the story's colour finish
        float lum=dot(c,vec3(.299,.587,.114));
        c=max(mix(vec3(lum),c,saturation),0.);
        c*=1.+warmth*vec3(.045,.008,-.055);
        c+=warmth*(.035*smoothstep(.45,.95,lum)*vec3(1.,.62,.25)-.025*(1.-smoothstep(0.,.4,lum))*vec3(.25,.35,1.));
        vec2 g=uv*vec2(1./ASPECT,1.);
        float fibre=noise(g*6.1)*.55+noise(g*23.)*.3+noise(g*71.)*.15;
        c*=1.-paper*(.5-fibre)*.16;
        c+=paper*(hash(gl_FragCoord.xy*.71)-.5)*.02;
    }
    vec2 m=(uv-.5)*vec2(1.24,1.);
    c*=1.-.33*pow(dot(m,m),1.52);
    c+=(hash(gl_FragCoord.xy+fract(tm)*111.)-.5)*.014;
    color=vec4(c,1.)*weight;
}
