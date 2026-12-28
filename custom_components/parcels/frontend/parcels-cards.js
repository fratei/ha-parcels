var Mt=globalThis,It=Mt.ShadowRoot&&(Mt.ShadyCSS===void 0||Mt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,zr=Symbol(),hi=new WeakMap,_t=class{constructor(e,r,n){if(this._$cssResult$=!0,n!==zr)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=r}get styleSheet(){let e=this.o,r=this.t;if(It&&e===void 0){let n=r!==void 0&&r.length===1;n&&(e=hi.get(r)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),n&&hi.set(r,e))}return e}toString(){return this.cssText}},mi=t=>new _t(typeof t=="string"?t:t+"",void 0,zr),T=(t,...e)=>{let r=t.length===1?t[0]:e.reduce((n,s,a)=>n+(o=>{if(o._$cssResult$===!0)return o.cssText;if(typeof o=="number")return o;throw Error("Value passed to 'css' function must be a 'css' function result: "+o+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(s)+t[a+1],t[0]);return new _t(r,t,zr)},fi=(t,e)=>{if(It)t.adoptedStyleSheets=e.map(r=>r instanceof CSSStyleSheet?r:r.styleSheet);else for(let r of e){let n=document.createElement("style"),s=Mt.litNonce;s!==void 0&&n.setAttribute("nonce",s),n.textContent=r.cssText,t.appendChild(n)}},Wr=It?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let r="";for(let n of e.cssRules)r+=n.cssText;return mi(r)})(t):t;var{is:rl,defineProperty:nl,getOwnPropertyDescriptor:il,getOwnPropertyNames:sl,getOwnPropertySymbols:al,getPrototypeOf:ol}=Object,Dt=globalThis,gi=Dt.trustedTypes,ll=gi?gi.emptyScript:"",dl=Dt.reactiveElementPolyfillSupport,bt=(t,e)=>t,jr={toAttribute(t,e){switch(e){case Boolean:t=t?ll:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let r=t;switch(e){case Boolean:r=t!==null;break;case Number:r=t===null?null:Number(t);break;case Object:case Array:try{r=JSON.parse(t)}catch{r=null}}return r}},bi=(t,e)=>!rl(t,e),_i={attribute:!0,type:String,converter:jr,reflect:!1,useDefault:!1,hasChanged:bi};Symbol.metadata??=Symbol("metadata"),Dt.litPropertyMetadata??=new WeakMap;var xe=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,r=_i){if(r.state&&(r.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((r=Object.create(r)).wrapped=!0),this.elementProperties.set(e,r),!r.noAccessor){let n=Symbol(),s=this.getPropertyDescriptor(e,n,r);s!==void 0&&nl(this.prototype,e,s)}}static getPropertyDescriptor(e,r,n){let{get:s,set:a}=il(this.prototype,e)??{get(){return this[r]},set(o){this[r]=o}};return{get:s,set(o){let c=s?.call(this);a?.call(this,o),this.requestUpdate(e,c,n)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??_i}static _$Ei(){if(this.hasOwnProperty(bt("elementProperties")))return;let e=ol(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(bt("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(bt("properties"))){let r=this.properties,n=[...sl(r),...al(r)];for(let s of n)this.createProperty(s,r[s])}let e=this[Symbol.metadata];if(e!==null){let r=litPropertyMetadata.get(e);if(r!==void 0)for(let[n,s]of r)this.elementProperties.set(n,s)}this._$Eh=new Map;for(let[r,n]of this.elementProperties){let s=this._$Eu(r,n);s!==void 0&&this._$Eh.set(s,r)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let r=[];if(Array.isArray(e)){let n=new Set(e.flat(1/0).reverse());for(let s of n)r.unshift(Wr(s))}else e!==void 0&&r.push(Wr(e));return r}static _$Eu(e,r){let n=r.attribute;return n===!1?void 0:typeof n=="string"?n:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,r=this.constructor.elementProperties;for(let n of r.keys())this.hasOwnProperty(n)&&(e.set(n,this[n]),delete this[n]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return fi(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,r,n){this._$AK(e,n)}_$ET(e,r){let n=this.constructor.elementProperties.get(e),s=this.constructor._$Eu(e,n);if(s!==void 0&&n.reflect===!0){let a=(n.converter?.toAttribute!==void 0?n.converter:jr).toAttribute(r,n.type);this._$Em=e,a==null?this.removeAttribute(s):this.setAttribute(s,a),this._$Em=null}}_$AK(e,r){let n=this.constructor,s=n._$Eh.get(e);if(s!==void 0&&this._$Em!==s){let a=n.getPropertyOptions(s),o=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:jr;this._$Em=s;let c=o.fromAttribute(r,a.type);this[s]=c??this._$Ej?.get(s)??c,this._$Em=null}}requestUpdate(e,r,n,s=!1,a){if(e!==void 0){let o=this.constructor;if(s===!1&&(a=this[e]),n??=o.getPropertyOptions(e),!((n.hasChanged??bi)(a,r)||n.useDefault&&n.reflect&&a===this._$Ej?.get(e)&&!this.hasAttribute(o._$Eu(e,n))))return;this.C(e,r,n)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,r,{useDefault:n,reflect:s,wrapped:a},o){n&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,o??r??this[e]),a!==!0||o!==void 0)||(this._$AL.has(e)||(this.hasUpdated||n||(r=void 0),this._$AL.set(e,r)),s===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(r){Promise.reject(r)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[s,a]of this._$Ep)this[s]=a;this._$Ep=void 0}let n=this.constructor.elementProperties;if(n.size>0)for(let[s,a]of n){let{wrapped:o}=a,c=this[s];o!==!0||this._$AL.has(s)||c===void 0||this.C(s,void 0,a,c)}}let e=!1,r=this._$AL;try{e=this.shouldUpdate(r),e?(this.willUpdate(r),this._$EO?.forEach(n=>n.hostUpdate?.()),this.update(r)):this._$EM()}catch(n){throw e=!1,this._$EM(),n}e&&this._$AE(r)}willUpdate(e){}_$AE(e){this._$EO?.forEach(r=>r.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(r=>this._$ET(r,this[r])),this._$EM()}updated(e){}firstUpdated(e){}};xe.elementStyles=[],xe.shadowRootOptions={mode:"open"},xe[bt("elementProperties")]=new Map,xe[bt("finalized")]=new Map,dl?.({ReactiveElement:xe}),(Dt.reactiveElementVersions??=[]).push("2.1.2");var Kr=globalThis,yi=t=>t,Ft=Kr.trustedTypes,vi=Ft?Ft.createPolicy("lit-html",{createHTML:t=>t}):void 0,Gr="$lit$",$e=`lit$${Math.random().toFixed(9).slice(2)}$`,Vr="?"+$e,cl=`<${Vr}>`,Ge=document,vt=()=>Ge.createComment(""),wt=t=>t===null||typeof t!="object"&&typeof t!="function",Yr=Array.isArray,Ti=t=>Yr(t)||typeof t?.[Symbol.iterator]=="function",qr=`[ 	
\f\r]`,yt=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,wi=/-->/g,ki=/>/g,qe=RegExp(`>|${qr}(?:([^\\s"'>=/]+)(${qr}*=${qr}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),xi=/'/g,$i=/"/g,Ri=/^(?:script|style|textarea|title)$/i,Qr=t=>(e,...r)=>({_$litType$:t,strings:e,values:r}),l=Qr(1),Tu=Qr(2),Ru=Qr(3),B=Symbol.for("lit-noChange"),d=Symbol.for("lit-nothing"),Si=new WeakMap,Ke=Ge.createTreeWalker(Ge,129);function Ei(t,e){if(!Yr(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return vi!==void 0?vi.createHTML(e):e}var Pi=(t,e)=>{let r=t.length-1,n=[],s,a=e===2?"<svg>":e===3?"<math>":"",o=yt;for(let c=0;c<r;c++){let p=t[c],h,g,m=-1,f=0;for(;f<p.length&&(o.lastIndex=f,g=o.exec(p),g!==null);)f=o.lastIndex,o===yt?g[1]==="!--"?o=wi:g[1]!==void 0?o=ki:g[2]!==void 0?(Ri.test(g[2])&&(s=RegExp("</"+g[2],"g")),o=qe):g[3]!==void 0&&(o=qe):o===qe?g[0]===">"?(o=s??yt,m=-1):g[1]===void 0?m=-2:(m=o.lastIndex-g[2].length,h=g[1],o=g[3]===void 0?qe:g[3]==='"'?$i:xi):o===$i||o===xi?o=qe:o===wi||o===ki?o=yt:(o=qe,s=void 0);let _=o===qe&&t[c+1].startsWith("/>")?" ":"";a+=o===yt?p+cl:m>=0?(n.push(h),p.slice(0,m)+Gr+p.slice(m)+$e+_):p+$e+(m===-2?c:_)}return[Ei(t,a+(t[r]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),n]},kt=class t{constructor({strings:e,_$litType$:r},n){let s;this.parts=[];let a=0,o=0,c=e.length-1,p=this.parts,[h,g]=Pi(e,r);if(this.el=t.createElement(h,n),Ke.currentNode=this.el.content,r===2||r===3){let m=this.el.content.firstChild;m.replaceWith(...m.childNodes)}for(;(s=Ke.nextNode())!==null&&p.length<c;){if(s.nodeType===1){if(s.hasAttributes())for(let m of s.getAttributeNames())if(m.endsWith(Gr)){let f=g[o++],_=s.getAttribute(m).split($e),k=/([.?@])?(.*)/.exec(f);p.push({type:1,index:a,name:k[2],strings:_,ctor:k[1]==="."?Ut:k[1]==="?"?Bt:k[1]==="@"?zt:Ye}),s.removeAttribute(m)}else m.startsWith($e)&&(p.push({type:6,index:a}),s.removeAttribute(m));if(Ri.test(s.tagName)){let m=s.textContent.split($e),f=m.length-1;if(f>0){s.textContent=Ft?Ft.emptyScript:"";for(let _=0;_<f;_++)s.append(m[_],vt()),Ke.nextNode(),p.push({type:2,index:++a});s.append(m[f],vt())}}}else if(s.nodeType===8)if(s.data===Vr)p.push({type:2,index:a});else{let m=-1;for(;(m=s.data.indexOf($e,m+1))!==-1;)p.push({type:7,index:a}),m+=$e.length-1}a++}}static createElement(e,r){let n=Ge.createElement("template");return n.innerHTML=e,n}};function Ve(t,e,r=t,n){if(e===B)return e;let s=n!==void 0?r._$Co?.[n]:r._$Cl,a=wt(e)?void 0:e._$litDirective$;return s?.constructor!==a&&(s?._$AO?.(!1),a===void 0?s=void 0:(s=new a(t),s._$AT(t,r,n)),n!==void 0?(r._$Co??=[])[n]=s:r._$Cl=s),s!==void 0&&(e=Ve(t,s._$AS(t,e.values),s,n)),e}var Ht=class{constructor(e,r){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=r}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:r},parts:n}=this._$AD,s=(e?.creationScope??Ge).importNode(r,!0);Ke.currentNode=s;let a=Ke.nextNode(),o=0,c=0,p=n[0];for(;p!==void 0;){if(o===p.index){let h;p.type===2?h=new nt(a,a.nextSibling,this,e):p.type===1?h=new p.ctor(a,p.name,p.strings,this,e):p.type===6&&(h=new Wt(a,this,e)),this._$AV.push(h),p=n[++c]}o!==p?.index&&(a=Ke.nextNode(),o++)}return Ke.currentNode=Ge,s}p(e){let r=0;for(let n of this._$AV)n!==void 0&&(n.strings!==void 0?(n._$AI(e,n,r),r+=n.strings.length-2):n._$AI(e[r])),r++}},nt=class t{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,r,n,s){this.type=2,this._$AH=d,this._$AN=void 0,this._$AA=e,this._$AB=r,this._$AM=n,this.options=s,this._$Cv=s?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,r=this._$AM;return r!==void 0&&e?.nodeType===11&&(e=r.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,r=this){e=Ve(this,e,r),wt(e)?e===d||e==null||e===""?(this._$AH!==d&&this._$AR(),this._$AH=d):e!==this._$AH&&e!==B&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Ti(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==d&&wt(this._$AH)?this._$AA.nextSibling.data=e:this.T(Ge.createTextNode(e)),this._$AH=e}$(e){let{values:r,_$litType$:n}=e,s=typeof n=="number"?this._$AC(e):(n.el===void 0&&(n.el=kt.createElement(Ei(n.h,n.h[0]),this.options)),n);if(this._$AH?._$AD===s)this._$AH.p(r);else{let a=new Ht(s,this),o=a.u(this.options);a.p(r),this.T(o),this._$AH=a}}_$AC(e){let r=Si.get(e.strings);return r===void 0&&Si.set(e.strings,r=new kt(e)),r}k(e){Yr(this._$AH)||(this._$AH=[],this._$AR());let r=this._$AH,n,s=0;for(let a of e)s===r.length?r.push(n=new t(this.O(vt()),this.O(vt()),this,this.options)):n=r[s],n._$AI(a),s++;s<r.length&&(this._$AR(n&&n._$AB.nextSibling,s),r.length=s)}_$AR(e=this._$AA.nextSibling,r){for(this._$AP?.(!1,!0,r);e!==this._$AB;){let n=yi(e).nextSibling;yi(e).remove(),e=n}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},Ye=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,r,n,s,a){this.type=1,this._$AH=d,this._$AN=void 0,this.element=e,this.name=r,this._$AM=s,this.options=a,n.length>2||n[0]!==""||n[1]!==""?(this._$AH=Array(n.length-1).fill(new String),this.strings=n):this._$AH=d}_$AI(e,r=this,n,s){let a=this.strings,o=!1;if(a===void 0)e=Ve(this,e,r,0),o=!wt(e)||e!==this._$AH&&e!==B,o&&(this._$AH=e);else{let c=e,p,h;for(e=a[0],p=0;p<a.length-1;p++)h=Ve(this,c[n+p],r,p),h===B&&(h=this._$AH[p]),o||=!wt(h)||h!==this._$AH[p],h===d?e=d:e!==d&&(e+=(h??"")+a[p+1]),this._$AH[p]=h}o&&!s&&this.j(e)}j(e){e===d?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},Ut=class extends Ye{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===d?void 0:e}},Bt=class extends Ye{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==d)}},zt=class extends Ye{constructor(e,r,n,s,a){super(e,r,n,s,a),this.type=5}_$AI(e,r=this){if((e=Ve(this,e,r,0)??d)===B)return;let n=this._$AH,s=e===d&&n!==d||e.capture!==n.capture||e.once!==n.once||e.passive!==n.passive,a=e!==d&&(n===d||s);s&&this.element.removeEventListener(this.name,this,n),a&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},Wt=class{constructor(e,r,n){this.element=e,this.type=6,this._$AN=void 0,this._$AM=r,this.options=n}get _$AU(){return this._$AM._$AU}_$AI(e){Ve(this,e)}},Ai={M:Gr,P:$e,A:Vr,C:1,L:Pi,R:Ht,D:Ti,V:Ve,I:nt,H:Ye,N:Bt,U:zt,B:Ut,F:Wt},ul=Kr.litHtmlPolyfillSupport;ul?.(kt,nt),(Kr.litHtmlVersions??=[]).push("3.3.3");var Ci=(t,e,r)=>{let n=r?.renderBefore??e,s=n._$litPart$;if(s===void 0){let a=r?.renderBefore??null;n._$litPart$=s=new nt(e.insertBefore(vt(),a),a,void 0,r??{})}return s._$AI(t),s};var Zr=globalThis,_e=class extends xe{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let r=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=Ci(r,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return B}};_e._$litElement$=!0,_e.finalized=!0,Zr.litElementHydrateSupport?.({LitElement:_e});var pl=Zr.litElementPolyfillSupport;pl?.({LitElement:_e});(Zr.litElementVersions??=[]).push("4.2.2");var re={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},Ae=t=>(...e)=>({_$litDirective$:t,values:e}),be=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,r,n){this._$Ct=e,this._$AM=r,this._$Ci=n}_$AS(e,r){return this.update(e,r)}update(e,r){return this.render(...r)}};var{I:hl}=Ai,Li=t=>t;var Ni=t=>t.strings===void 0,Oi=()=>document.createComment(""),it=(t,e,r)=>{let n=t._$AA.parentNode,s=e===void 0?t._$AB:e._$AA;if(r===void 0){let a=n.insertBefore(Oi(),s),o=n.insertBefore(Oi(),s);r=new hl(a,o,t,t.options)}else{let a=r._$AB.nextSibling,o=r._$AM,c=o!==t;if(c){let p;r._$AQ?.(t),r._$AM=t,r._$AP!==void 0&&(p=t._$AU)!==o._$AU&&r._$AP(p)}if(a!==s||c){let p=r._$AA;for(;p!==a;){let h=Li(p).nextSibling;Li(n).insertBefore(p,s),p=h}}}return r},Ce=(t,e,r=t)=>(t._$AI(e,r),t),ml={},jt=(t,e=ml)=>t._$AH=e,Mi=t=>t._$AH,qt=t=>{t._$AR(),t._$AA.remove()};var Ii=(t,e,r)=>{let n=new Map;for(let s=e;s<=r;s++)n.set(t[s],s);return n},q=Ae(class extends be{constructor(t){if(super(t),t.type!==re.CHILD)throw Error("repeat() can only be used in text expressions")}dt(t,e,r){let n;r===void 0?r=e:e!==void 0&&(n=e);let s=[],a=[],o=0;for(let c of t)s[o]=n?n(c,o):o,a[o]=r(c,o),o++;return{values:a,keys:s}}render(t,e,r){return this.dt(t,e,r).values}update(t,[e,r,n]){let s=Mi(t),{values:a,keys:o}=this.dt(e,r,n);if(!Array.isArray(s))return this.ut=o,a;let c=this.ut??=[],p=[],h,g,m=0,f=s.length-1,_=0,k=a.length-1;for(;m<=f&&_<=k;)if(s[m]===null)m++;else if(s[f]===null)f--;else if(c[m]===o[_])p[_]=Ce(s[m],a[_]),m++,_++;else if(c[f]===o[k])p[k]=Ce(s[f],a[k]),f--,k--;else if(c[m]===o[k])p[k]=Ce(s[m],a[k]),it(t,p[k+1],s[m]),m++,k--;else if(c[f]===o[_])p[_]=Ce(s[f],a[_]),it(t,s[m],s[f]),f--,_++;else if(h===void 0&&(h=Ii(o,_,k),g=Ii(c,m,f)),h.has(c[m]))if(h.has(c[f])){let F=g.get(o[_]),S=F!==void 0?s[F]:null;if(S===null){let Pe=it(t,s[m]);Ce(Pe,a[_]),p[_]=Pe}else p[_]=Ce(S,a[_]),it(t,s[m],S),s[F]=null;_++}else qt(s[f]),f--;else qt(s[m]),m++;for(;_<=k;){let F=it(t,p[k+1]);Ce(F,a[_]),p[_++]=F}for(;m<=f;){let F=s[m++];F!==null&&qt(F)}return this.ut=o,jt(t,p),B}});var Di="important",fl=" !"+Di,ne=Ae(class extends be{constructor(t){if(super(t),t.type!==re.ATTRIBUTE||t.name!=="style"||t.strings?.length>2)throw Error("The `styleMap` directive must be used in the `style` attribute and must be the only part in the attribute.")}render(t){return Object.keys(t).reduce((e,r)=>{let n=t[r];return n==null?e:e+`${r=r.includes("-")?r:r.replace(/(?:^(webkit|moz|ms|o)|)(?=[A-Z])/g,"-$&").toLowerCase()}:${n};`},"")}update(t,[e]){let{style:r}=t.element;if(this.ft===void 0)return this.ft=new Set(Object.keys(e)),this.render(e);for(let n of this.ft)e[n]==null&&(this.ft.delete(n),n.includes("-")?r.removeProperty(n):r[n]=null);for(let n in e){let s=e[n];if(s!=null){this.ft.add(n);let a=typeof s=="string"&&s.endsWith(fl);n.includes("-")||a?r.setProperty(n,a?s.slice(0,-11):s,a?Di:""):r[n]=s}}return B}});var z=Ae(class extends be{constructor(t){if(super(t),t.type!==re.PROPERTY&&t.type!==re.ATTRIBUTE&&t.type!==re.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!Ni(t))throw Error("`live` bindings can only contain a single expression")}render(t){return t}update(t,[e]){if(e===B||e===d)return e;let r=t.element,n=t.name;if(t.type===re.PROPERTY){if(e===r[n])return B}else if(t.type===re.BOOLEAN_ATTRIBUTE){if(!!e===r.hasAttribute(n))return B}else if(t.type===re.ATTRIBUTE&&r.getAttribute(n)===e+"")return B;return jt(t),e}});var Jr="parcels";function ye(t,e,r){return t.callService(Jr,e,r,void 0,!1)}async function Xr(t,e,r){let s=(await t.callService(Jr,e,r,void 0,!1,!0))?.response;return typeof s=="object"&&s!==null?s:null}async function Fi(t,e,r){let n=(await Xr(t,e,r))?.parcel_id;return typeof n=="string"&&n!==""?n:null}function A(t,e,r={}){return t.callWS({...r,type:`${Jr}/${e}`})}var Se={amazon:"Amazon Logistics",asendia:"Asendia",bpost:"bpost",brt:"BRT",cainiao:"Cainiao",chronopost:"Chronopost",colissimo:"Colissimo",correos:"Correos",correos_express:"Correos Express",ctt:"CTT",ctt_expresso:"CTT Expresso",deutsche_post:"Deutsche Post",dhl:"DHL",dpd:"DPD",evri:"Evri",fedex:"FedEx",gls:"GLS",hermes:"Hermes",inpost:"InPost",la_poste:"La Poste",mondial_relay:"Mondial Relay",mrw:"MRW",nacex:"Nacex",paack:"Paack",postnl:"PostNL",poste_italiane:"Poste Italiane",royal_mail:"Royal Mail",sda:"SDA",seur:"SEUR",tnt:"TNT",ups:"UPS",usps:"USPS",vinted_go:"Vinted Go",yunexpress:"YunExpress",other:"Other"},Hi={ctt_expresso:"ctt",correos_express:"correos",deutsche_post:"dhl",seur:"dpd",evri:"hermes",colissimo:"la_poste",tnt:"fedex",vinted_go:"inpost"};function en(t){return!t||t==="other"?null:Object.hasOwn(Hi,t)?Hi[t]??t:t}function Kt(){return Object.entries(Se).filter(([t])=>t!=="other").map(([t,e])=>({id:t,name:e})).sort((t,e)=>t.name.localeCompare(e.name,"en",{sensitivity:"base"})).concat([{id:"other",name:Se.other??"Other"}])}function Ui(t){return Object.hasOwn(Se,t)?Se[t]??t:t}var i={weekCardName:"Parcels week",weekCardDescription:"A Monday to Sunday calendar of your parcel deliveries.",listCardName:"Parcels without a date",listCardDescription:"Active parcels that don't have a delivery date yet.",todayCardName:"Parcels today",todayCardDescription:"Today's deliveries and pickups, and the next delivery. Hides while there's nothing.",reviewCardName:"Parcels review",reviewCardDescription:"E-mails and possible duplicates that need a decision. Shown to administrators, and to others while one of their private parcels may be a duplicate.",defaultWeekTitle:"Parcels",defaultListTitle:"No date yet",defaultReviewTitle:"Parcels review",defaultTodayTitle:"Today",todayNothing:"Nothing today",todayNext:"Next",todayNextMore:"+{count} that day",todayHiddenNote:"Hidden on the dashboard while there's nothing today and nothing next.",tomorrow:"Tomorrow",loading:"Loading parcels\u2026",loadError:"Couldn't load parcels: {message}",refreshError:"Couldn't update parcels: {message}",unknownError:"Unknown error",close:"Close",cancel:"Cancel",save:"Save",dismissMessage:"Dismiss message",configInvalid:"Invalid configuration: expected a map of options.",configTitle:'Invalid configuration: "title" must be text.',configShowArchived:'Invalid configuration: "show_archived" must be true or false.',configPerson:'Invalid configuration: "person" must be a person, such as person.alex.',configHideWhenEmpty:'Invalid configuration: "hide_when_empty" must be true or false.',configAppearance:'Invalid configuration: "appearance" must be card or plain.',previousWeek:"Previous week",nextWeek:"Next week",today:"Today",goToToday:"Go to the current week",weekNavigation:"Week navigation",weekOf:"Week of {range}",refresh:"Check mailboxes now",refreshFailed:"Couldn't check the mailboxes: {message}",addParcel:"Add parcel",searchParcels:"Search parcels",searchTitle:"Search parcels",searchLabel:"Shop, carrier, item, tracking or order number",searchHint:"Every parcel Parcels keeps, archived ones included until Parcels forgets them. Someone else's private parcels show only as private.",searchResults:"Parcels found",searchNone:"No parcels found",searchOne:"1 parcel found",searchMany:"{count} parcels found",searchMore:"Showing the first {count}: type more to narrow them.",searchNotMine:"Not for this home",exportParcels:"Export parcels",exportTitle:"Export parcels",exportIntro:"A file with a row for each parcel you can see here, archived ones included until Parcels forgets them: its shop, carrier, numbers, status, days and items. Never a PIN, a pickup code or a link. Someone else's private parcels aren't in it.",exportFormat:"Format",exportCsv:"CSV, for spreadsheets",exportJson:"JSON, with the exact values",exportSeparator:"Separator",exportComma:"Comma (,)",exportSemicolon:"Semicolon (;)",exportSeparatorHint:"Excel in a language that writes decimals with a comma, as Portuguese or German, expects a semicolon.",exportArchived:"Include archived parcels",exportPreparing:"Preparing the file\u2026",exportReadyOne:"1 parcel",exportReady:"{count} parcels",exportDownload:"Download",exportShare:"Share",exportCopy:"Copy",exportShowText:"Show as text",exportTextLabel:"The file's text: select it and copy it",exportDownloaded:"Downloading {filename}.",exportShared:"Shared.",exportCopied:"Copied. Paste it in a spreadsheet or a text file.",exportCopyFailed:"Couldn't copy it: download it instead.",exportShareFailed:"Couldn't share it: download it instead.",exportFailed:"Couldn't make the file.",statistics:"Delivery statistics",statsTitle:"Delivery statistics",statsPeriod:"Months",statsLast3:"Last 3 months",statsLast12:"Last 12 months",statsGroup:"By",statsCarriers:"Carriers",statsShops:"Shops",statsLoading:"Loading the statistics\u2026",statsFailed:"Couldn't load the statistics.",statsSummary:"{count} parcels delivered, {from} to {to}.",statsSummaryOne:"1 parcel delivered, {from} to {to}.",statsPrivate:"{count} private parcels not counted.",statsPrivateOne:"1 private parcel not counted.",statsNone:"No deliveries in these months.",statsScrollHint:"Scroll sideways to see every column.",statsCarrier:"Carrier",statsShop:"Shop",statsDelivered:"Delivered",statsTypical:"Typical",statsSlowest:"Slowest",statsOnTime:"On time",statsEarly:"Early",statsLate:"Late",statsMissed:"Missed",statsPickups:"Picked up",statsAll:"All",statsUnknownCarrier:"Unknown carrier",statsUnknownShop:"Unknown shop",statsDay:"1 day",statsDays:"{count} days",statsDaysMore:"over 30 days",statsApprox:"about {value}",statsOnTimeOf:"{count} of {total}",statsPercent:"{percent}%",statsSortBy:"Sort by {column}",statsNoteOnTime:"On time: delivered by the end of the first day or window that the shop or the carrier promised and Parcels saw, early ones included; the shop may have promised another before. A percentage shows from 20 parcels with a promise.",statsNoteDays:"Typical and slowest: working days from shipped to delivered, without the day it shipped; a delivery on a later day counts at least one, even on a Saturday. The slowest, which 9 in 10 deliveries took or less, shows from 30 parcels and is approximate.",statsNoteCount:"Missed: parcels whose delivery was missed at least once. Picked up: collected at a point or locker. Deliveries Parcels inferred count, but not for days or on time; parcels marked Not mine don't. The totals stay after Parcels forgets the parcels.",testEmail:"Test this e-mail",testEmailLabel:"Test this e-mail: {row}",testEmailTitle:"Test this e-mail",testEmailIntro:"How Parcels reads this e-mail now, and what it would do with it. Nothing changes: no parcel, list, notification or statistic.",testEmailLoading:"Reading the e-mail\u2026",testEmailFailed:"Couldn't read the e-mail.",testFromMailbox:"Downloaded again from its mailbox.",testFromFile:"From the file {name}.",testFromAFile:"From a file.",testCheckedAs:"Its sender is checked with the authentication results that {provider}'s server wrote at its top, as they are in the file: nothing proves a file's headers.",testNotChecked:"It has no authentication results from Gmail's or Outlook.com's server on top, so its sender can't be verified.",testGmail:"Gmail",testOutlook:"Outlook.com",testFrom:"From",testSubject:"Subject",testReceived:"Received",testReadingTitle:"How Parcels reads it",testReader:"Reader",testReaderNone:"None: nothing recognised it",testReaderAi:"The local AI",testKind:"Kind",testConfidence:"Confidence",testShop:"Shop",testOrders:"Order numbers",testItems:"Items",testShipment:"Shipment {number}",testNoShipment:"No shipment.",testCarrier:"Carrier",testNumber:"Tracking number",testNone:"None",testStatus:"Says",testExpected:"Expected",testWindow:"Time window",testPickupPoint:"Pickup point",testCode:"Code",testCodeFound:"Found, not shown",testCollectBy:"Collect by",testNextAttempt:"Next attempt",testWhyTitle:"Why",testSenderVerified:"{domain}: verified ({method}) and a sender Parcels knows or you trust.",testSenderUnknown:"{domain}: authenticated ({method}), but not a sender Parcels knows or you trust.",testSenderUnverified:"{domain}: not verified. {reason}.",testSenderShopify:"Sent through Shopify.",testNotes:"Notes",testWouldTitle:"What Parcels would do now",testWouldOwn:"A parcel of its own.",testWouldJoin:"Joins {parcels}.",testWouldJoinMany:"Joins {parcels}, as one parcel.",testWouldHidden:"a parcel you can't see",testWouldNothing:"Nothing to add to a parcel.",testWouldReview:"Needs review: {reason}.",testWouldAi:"Waits for the local AI to read it: {reason}.",testWouldFiltered:"Filtered: not about a parcel, from a sender Parcels doesn't know.",testWouldIgnored:"Ignored: you ignore this sender.",testWouldUnverified:"Ignored: not about a parcel, and its sender isn't verified.",testWouldNotParcel:"Nothing: it isn't about a parcel.",testWouldRefund:"Nothing: it's about a refund, not a parcel.",testWouldReturn:"A return pickup, listed with returns.",testWouldUnknown:"Something this page doesn't know: {action}.",testAiTitle:"The local AI",testAiRead:"Read with the local AI",testAiHint:"Asks the local AI how it reads this e-mail, as it would for an e-mail Parcels isn't sure about. It may take a minute or more; nothing it reads is kept.",testAiReading:"Waiting for the local AI\u2026",testAiTime:"Answered in {seconds} s.",testAiTimeOne:"Answered in 1 s.",testAiNotConfigured:"No local AI is set up in the Parcels options.",testAiTimeout:"The local AI took too long.",testAiUnavailable:"The local AI wasn't available.",testAiRefused:"The AI task isn't a local one, so Parcels doesn't use it.",testAiBadOutput:"The local AI's answer wasn't usable.",testAiFailed:"The local AI didn't answer.",testAiRejected:"Its answer didn't pass Parcels' checks, so nothing in it would be used.",testSampleTitle:"Sample with personal data replaced",testSampleMake:"Make a sample",testSampleHint:"A copy of this e-mail to share in a bug report, with names, addresses, phone numbers, e-mail addresses, numbers, codes, items, pickup points and the personal parts of links replaced, and images and attachments removed. Made in memory; nothing is kept.",testSampleMaking:"Making the sample\u2026",testSampleWarning:"Review it before you share it: it's a made-up test e-mail that still needs your eyes, not an anonymous one. Dates, the shop and what was bought can still identify an order, and the leak check only proves that the values Parcels knew are gone.",testSampleSame:"The sample reads the same as the e-mail, and none of the values Parcels found in it is left.",testSampleRefused:"Couldn't make a safe sample of this e-mail.",testSampleParts:"How it was sent, part by part:",testSamplePartBytes:"{type}, {bytes} bytes",testSamplePartByte:"{type}, 1 byte",testSamplePartFile:"a file",testReadText:"The text Parcels read",testReadTextHint:"What Parcels' readers get of this e-mail, with codes and the secrets of links hidden. Shown to administrators only; nothing is kept.",testReadTextEmpty:"Parcels read no text in this e-mail.",testSampleOriginal:"This e-mail",testSampleCopy:"The sample",testSampleReplaced:"Replaced",testSampleCount:"{kind}: {count}",testSampleFormats:"{before} \u2192 {after}",testSampleDownload:"Download .eml",testSampleShare:"Share",testSampleDownloaded:"Downloading {filename}.",testSampleShared:"Shared.",testSampleShareFailed:"Couldn't share it: download it instead.",recipientLabel:"For",recipientAutomatic:"{name} \xB7 named in its e-mail",recipientConfirmed:"{name} \xB7 you said so",recipientNotFor:"Not for {name}",recipientQuestion:"For {name}?",recipientQuestionHint:"Its e-mail names who it's for, and it may be {name}. Nothing changes until you say Yes; a No is remembered for this parcel.",recipientYes:"Yes",recipientNo:"No",recipientYesLabel:"Yes, it's for {name}",recipientNoLabel:"No, it isn't for {name}",testRecipient:"Who it's for",timelineTranslated:"Translated",timelineOriginal:"Original",timelineShowOriginal:"Show original",timelineShowTranslation:"Show translation",testFile:"Test an .eml file",testFileHint:"An e-mail saved from your mailbox as an .eml file, up to 1 MB: Parcels reads it in memory, as Test this e-mail does, and keeps nothing.",testFileTooLarge:"That file is larger than 1 MB.",testFileUnreadable:"Couldn't open that file.",calendarFeed:"Deliveries in your phone's calendar",feedTitle:"Deliveries in your calendar",feedIntro:"Your phone's calendar can show the deliveries you see here: Apple Calendar, Google Calendar and Outlook subscribe to a private link, which Parcels keeps up to date.",feedWhat:"Each delivery shows its shop, carrier, status, time window and pickup point, never its tracking number or PIN. Someone else's private parcels aren't in it.",feedItemsOn:'Item names are included, as "Show item names on the lock screen and in calendars" is on in the Parcels options.',feedItemsOff:"Item names aren't included.",feedPrivacy:"Anyone with the link can see these deliveries without signing in, so keep it to yourself. You can make a new link or stop sharing here at any time.",feedLoading:"Loading your link\u2026",feedCreate:"Make a link",feedLink:"Your calendar link",feedCopy:"Copy link",feedCopied:"Copied. Paste it in your calendar app.",feedCopyFailed:"Couldn't copy automatically. The link is selected, so you can copy it yourself.",feedHowTitle:"Adding it to a calendar",feedHowApple:"iPhone and iPad: in Settings, Apps \u203A Calendar \u203A Calendar Accounts \u203A Add Account \u203A Other \u203A Add Subscribed Calendar, then paste the link. Mac: in Calendar, File \u203A New Calendar Subscription.",feedHowGoogle:"Google Calendar: on a computer, in Google Calendar, Other calendars \u203A + \u203A From URL, then paste the link. Google can take hours to show changes.",feedHowOutlook:"Outlook: Add calendar \u203A Subscribe from web, then paste the link.",feedReach:"Calendar apps fetch the link from Home Assistant, so your phone must reach this address. Google and Outlook fetch it from their servers, so for them it must be reachable from the internet.",feedNoUrl:"Home Assistant doesn't know its own address, so this is the one this browser uses. Set Home Assistant's URLs in Settings \u203A System \u203A Network.",feedReset:"New link",feedResetAsk:"Make a new link? The current one stops working: calendars that use it stop updating until you give them the new one.",feedResetDone:"New link made. The old one no longer works.",feedDelete:"Stop sharing",feedDeleteAsk:"Stop sharing? The link stops working, and calendars that use it stop updating. Remove the calendar from them too.",feedDeleteDone:"Sharing stopped. The link no longer works.",noDeliveriesThisWeek:"No deliveries this week",noDeliveriesThisDay:"No deliveries",filterLabel:"Show parcels",filterAll:"All",filterActive:"Active",filterRecent:"Recent",filterRecentHint:"Changed or expected this week",filterCompleted:"Completed",filterAttention:"Needs attention",filterAttentionHint:"Late, past their delivery window, without news for days, or delayed",filterEmptyWeek:"Nothing to show this week with this filter",filterNote:"Filter: {filter}",filterShowAll:"Show all",todayTag:"Today",lateGroup:"Late",lateExpected:"Late \xB7 expected {date}",lateSince:"Late \xB7 since {date}",lateExpectedLabel:"Late, expected {date}",lateSinceLabel:"Late since {date}",attentionOne:"1 needs attention",attentionMany:"{count} need attention",attentionLabel:"Show the parcels that need attention",attentionLaterOne:"1 more in a later week",attentionLater:"{count} more in later weeks",attentionLaterLabel:"Go to the first later week with a parcel that needs attention",windowMissed:"Window missed",windowMissedAt:"Window missed \xB7 {window}",windowMissedLabel:"Delivery window missed",windowMissedAtLabel:"Delivery window {window} missed",stuckOne:"No news for 1 working day",stuckDays:"No news for {count} working days",stuckNoDays:"No news for a while",delayed:"Delayed",noticeWindowMissed:"It was expected today, {window}, and isn't delivered yet.",noticeLate:"It was expected on {date} and isn't delivered yet.",noticeLateSince:"A delivery was missed or there was a problem on {date}, and it isn't delivered yet.",noticeStuck:"{stuck}: the last came {when}. The carrier's tracking may know more.",noticeStuckNoWhen:"{stuck}. The carrier's tracking may know more.",noticeDelayed:"The carrier said it's delayed ({when}).",noticeDelayedNoWhen:"The carrier said it's delayed.",estimated:"Estimated {date}",estimatedOn:"estimated {date}",estimateShopCarrier:"{count} earlier deliveries by {carrier} from this shop",estimateCarrier:"{count} earlier deliveries by {carrier}",estimateShop:"{count} earlier deliveries from this shop",estimateThisCarrier:"this carrier",estimateSameDay:"the same day",estimateOneDay:"1 working day",estimateDays:"{count} working days",estimateDayRange:"{low}\u2013{high} working days",estimateAfterShipping:"after shipping",estimateAfterOrder:"after the order",estimateReason:"From {deliveries}, which mostly took {days} {after}.",attentionReviewOne:"1 to review",attentionReview:"{count} to review",attentionReviewLabel:"Go to Needs review",reviewCardMissing:"Add the Parcels review card to this page to see what needs review.",privateParcel:"Private parcel",unnamedParcel:"Parcel",packages:"{count} packages",carrierNotKnown:"Carrier not known yet",carrierNotKnownLabel:"carrier not known yet",carrierIs:"carrier {carrier}",hasCode:"PIN in the details",pin:"PIN {code}",unknownSeller:"Unknown seller",itemsCount:"{count} items",itemsNotKnown:"Items not known yet",possibly:"Possibly: {items}",possiblyOr:" or ",itemsMore:"{name} +{count}",possibleMatches:"Possibly the same package as",possibleHintOrderMany:"Not confirmed: the carrier's e-mails for these deliveries don't name an order. Merge the one this package came in, or rule out the others.",possibleHintOrderOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge it if this package came in it, or rule it out.",possibleHintDeliveryMany:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order that came in it, or rule out the others.",possibleHintDeliveryOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order if it came in it, or rule it out.",possibleHintStemMany:"Not confirmed: this parcel's e-mails name only a shipment that several packages share. Merge the package they're about, or rule out the others.",possibleHintStemOne:"Not confirmed: this parcel's e-mails name only a shipment reference. Merge the package if they're about it, or rule it out.",possibleHintShipment:"Not confirmed: an e-mail names only the shipment this package is part of. Merge it if it's about this package, or rule it out.",possibleHintAmazonMany:"Not confirmed: Amazon's tracking fits these deliveries equally well. Merge the one this package came in, or rule out the others.",possibleHintAmazonOne:"Not confirmed: Amazon's tracking fits this delivery's times. Merge it if this package came in it, or rule it out.",possibleHintAmazonDeliveryMany:"Not confirmed: Amazon's tracking of these orders fits this delivery's times. Merge the ones that came in it, and rule out the rest.",possibleHintAmazonDeliveryOne:"Not confirmed: Amazon's tracking of this order fits this delivery's times. Merge the order if it came in it, or rule it out.",possibleHintSameOrderMany:"Not confirmed: these name the same order, which may come in more than one package. Merge the one about this package, or rule out the others.",possibleHintSameOrderOne:"Not confirmed: both name the same order, which may come in more than one package. Merge it if it's about the same package, or rule it out.",possibleHintBoxMore:"An order was merged into this box. Merge any other order that came in it, then select Done.",possibleHintBoxMoreOrder:"Another order was merged into this box. Merge this one too if it came in it, or rule it out.",boxMoreTitle:"Merge another order into this box?",mergeMakesPrivate:"Merging makes it private: only its owners will see it.",orderNewsHint:"Select Edit and add the tracking number of the package that came. Once one of the order's packages is delivered, this leaves Needs review by itself.",boxMoreHint:"Merge each other order that came in this box. Select Done when the others didn't.",boxDoneLabel:"Done: no other order came in {title}",candidateEmail:"1 e-mail from {name}",candidateEmails:"{count} e-mails from {name}",candidateUpdate:"1 update from {name}",candidateUpdates:"{count} updates from {name}",candidateMore:"+{count} more",carrierEmailsNoItems:"Carrier e-mails don't list items",trackingNoItems:"Tracking updates don't list items",couldAlsoBe:"Could also be: {list}",couldAlsoBeOrder:"{items} (order {tail})",notThisOne:"Not this one",notThisOneLabel:"{candidate} isn't {title}",aiBadge:"AI",aiBadgeLabel:"found by the local AI",aiFilledLabel:"details filled in by the local AI",privateLabel:"private",autoMerged:"Auto-merged \u2014 check",autoMergedLabel:"merged automatically, please check",undo:"Undo",undoMergeLabel:"Undo the automatic merge of {title}",undoFailed:"Couldn't undo the merge: {message}",keep:"Keep",keepMergeLabel:"Keep the automatic merge of {title}",keepFailed:"Couldn't keep the merge: {message}",inferred:"Delivery inferred \u2014 check",inferredLabel:"delivery inferred, please check",undoInferredLabel:"Undo the inferred delivery of {title}",undoInferredFailed:"Couldn't undo the delivery: {message}",keepInferredLabel:"Keep the inferred delivery of {title}",keepInferredFailed:"Couldn't keep the delivery: {message}",handDeliveredNotice:"Marked delivered by hand. Undo if it hasn't arrived.",undoHandDeliveredLabel:"Undo marking {title} delivered",notMineNotice:"Archived as not for this home, with a notification's Not mine button. Undo brings it back.",undoNotMineLabel:"Undo archiving {title} as not mine",notMineLine:"Not for this home:",notMineOpenLabel:"{title}, not for this home",notMineOpenTitle:"Open its details, where Undo brings it back",awaitingNumber:"No tracking number from the shop",awaitingNumberLabel:"no tracking number from the shop",awaitingNumberNotice:"No tracking number from the shop. Find it on the shop's order page, then add it here.",awaitingNumberNoLinkNotice:"No tracking number from the shop. Find it in your account on the shop's website, then add it here.",openOrderPage:"Open order page",openOrderPageLabel:"Open the order page of {title}",addTrackingNumber:"Add tracking number",addTrackingNumberLabel:"Add a tracking number to {title}",addTrackingNumberHint:"Parcels finds the carrier from the number.",continuesBefore:"started before this week",continuesAfter:"continues after this week",deliveredOn:"delivered {date}",returnedOn:"returned {date}",expectedOn:"expected {date}",readyForPickupSince:"ready for pickup since {date}",waitingForPickupSince:"waiting for pickup at {point} since {date}",waitingForPickup:"Waiting for pickup",waitingForPickupAt:"Waiting for pickup at {point}",afterMissedDelivery:"after a missed delivery",fromTomorrow:"from tomorrow",fromDate:"from {date}",statusOn:"{status} on {date}",windowFrom:"from {time}",windowUntil:"until {time}",noUndatedParcels:"Every active parcel has a delivery date.",noUndatedMatch:"No parcels without a date match this filter.",tabReview:"Needs review",tabFiltered:"Filtered",tabCount:"{label} ({count})",possibleDuplicate:"Possible duplicate",suggestionTitle:"Same parcel as {parcel}?",suggestionHint:"Merge the parcel that is the same one, or keep them apart.",reasonIs:"Reason: {reason}",mergeSuggested:"Merge",mergeSuggestedLabel:"Merge {candidate} into {title}",keepApart:"Keep apart",keepApartLabel:"Keep {title} apart from these parcels",reviewDoneMerged:"Merged. Nothing else to review.",reviewDoneKeptApart:"Kept apart. Nothing else to review.",reviewDoneNothing:"Nothing else to review.",reviewTabs:"Review lists",emptyReview:"Nothing to review.",emptyFiltered:"No filtered e-mails.",filteredHint:"E-mails the local AI classed as not about a parcel, and e-mails removed from a parcel in its details. Restore reads one again.",receivedOn:"Received {date}",noSubject:"(no subject)",mailboxOf:"Mailbox: {owner}",unverifiedSender:"Unverified sender",unverifiedSenderHint:"This e-mail didn't pass the sender checks (DKIM/DMARC). Make sure it's genuine before you accept it.",paymentRequest:"This may be a scam",paymentRequestHint:"{carrier} says it never asks for payment online. Don't pay through this e-mail: check with {carrier} on its own site or app. Accept adds only its tracking number, never a customs hold.",paymentRequestHintAny:"The carrier says it never asks for payment online. Don't pay through this e-mail: check with the carrier on its own site or app. Accept adds only its tracking number, never a customs hold.",aiSuggestionLabel:"read by the local AI",suggestion:"Suggestion",noSuggestion:"No suggestion. Use Edit to enter the details yourself.",accept:"Accept",acceptWithChanges:"Accept with changes",edit:"Edit",dismiss:"Dismiss",trustSender:"Trust this sender",trustSenderHint:"Treat e-mails from {domain} as a known sender from now on",trustQuestion:"Trust {domain}? This e-mail failed the sender checks, and anyone can send e-mail that claims to come from {domain}. Its e-mails waiting here will be added as they are.",trustConfirm:"Trust {domain}",trustedSenderNote:"You trust {domain}, but this e-mail failed the sender checks. Make sure it's genuine before you accept it.",trustDone:"Trusted {domain}.",trustDoneWith:"Trusted {domain}: {parts}.",trustAddedOne:"added 1 e-mail",trustAddedMany:"added {count} e-mails",trustRecheckOne:"reading 1 e-mail again",trustRecheckMany:"reading {count} e-mails again",trustKeptOne:"1 still needs review",trustKeptMany:"{count} still need review",listAnd:"{list} and {last}",unreadOne:"Couldn't read 1 e-mail",unreadMany:"Couldn't read {count} e-mails",unreadFrom:"{unread}, from {senders}.",unreadOthers:"others",unreadUnknownOne:"an unknown sender",unreadUnknownMany:"unknown senders",unreadHint:"Parcels tried each one several times over a few days. Try again reads them now; Dismiss leaves them unread.",unreadNewest:"Newest received {date}",unreadRetryHint:"Read these e-mails again now",unreadDismissHint:"Leave these e-mails unread. Parcels won't try them again.",retryDoneWith:"Tried again: {parts}.",retryNothing:"No e-mails were waiting to be read again.",retryReadOne:"read 1 e-mail",retryReadMany:"read {count} e-mails",retryFailedOne:"1 still couldn't be read",retryFailedMany:"{count} still couldn't be read",retryGoneOne:"1 is no longer in the mailbox",retryGoneMany:"{count} are no longer in the mailbox",senderChecks:"Sender check details",failedChecks:"Checks the AI answer failed",aiNotes:"Notes on the AI answer",aiNotesHint:"What Parcels changed in the answer while checking it. These aren't failed checks.",checkHeaders:"Authentication headers",checkServers:"Servers, in order",checkNoServer:"(no name)",checkOriginals:"Renamed by the mail provider",checkUsed:"Header used",checkUsedNone:"None",checkUsedHeader:"Header {n}",checkNoResult:"none",ignoreSender:"Ignore this sender",ignoreSenderHint:"Skip e-mails from {domain} from now on",ignoreQuestion:"Ignore every e-mail from {domain}? Parcels stops reading its e-mails, including news about parcels already added, and removes its e-mails from Needs review and Filtered. You can stop ignoring it under Filtered.",ignoreConfirm:"Ignore {domain}",dismissKnownHint:"Remove only this e-mail. Parcels keeps reading the other e-mails from {domain}.",dismissFreeMailHint:"Remove only this e-mail. Anyone can send e-mail from {domain}, so Parcels can't trust or ignore it.",ignoredSenders:"Ignored senders",ignoredSendersHint:"Parcels doesn't read e-mails from these senders. Stop ignoring one to read its recent e-mails again.",stopIgnoring:"Stop ignoring",stopIgnoringLabel:"Stop ignoring {domain}",unignoreDone:"Stopped ignoring {domain}. Parcels reads its recent e-mails again.",ignoreDone:"Parcels now ignores {domain}. You can stop ignoring it under Filtered.",restore:"Restore",clear:"Clear",clearHint:"Remove this e-mail from the list. It won't be read again.",clearAll:"Clear all",clearAllQuestion:"Clear all filtered e-mails? They won't be read again.",aiQueueOne:"1 e-mail waiting for the local AI",aiQueueMany:"{count} e-mails waiting for the local AI",aiQueueMinutes:"{queue}, about {minutes} min",aiQueueHours:"{queue}, about {hours} h",fieldKind:"Type",fieldMerchant:"Merchant",fieldCarrier:"Carrier",fieldTrackingNumber:"Tracking number",fieldTrackingNumbers:"Tracking numbers",fieldOrderNumbers:"Order numbers",fieldReference:"Shipment reference",fieldEtaStart:"Expected from",fieldEtaEnd:"Expected until",fieldWindowStart:"Time window from",fieldWindowEnd:"Time window until",fieldPickupPoint:"Pickup point",fieldPickupCode:"PIN or pickup code",fieldItems:"Items",fieldPrivate:"Private (only the owners can see it)",fieldReturnReminder:"Remind everyone 2 days before the return window closes",fieldReportReminder:"Remind everyone before the last day to report a problem",returnBy:"Return by",reportBy:"Report a problem by",returnLastDay:"last day",returnOneDayLeft:"1 day left",returnDaysLeft:"{count} days left",returnTypicalHint:"Typical for this shop; its own terms decide.",reportTypicalHint:"The marketplace's time to report a problem with the item, from its delivery; its own terms decide.",hintList:"Separate with commas or new lines.",hintItems:"One per line.",carrierAuto:"Detect automatically",carrierUnknown:"Unknown",details:"Parcel details",status:"Status",sinceDate:"since {date}",reportedDate:"reported {date}",dateNotKnown:"Date not known",dateNotKnownInline:"date not known",dayTimeNotKnown:"{day}, time not known",carrier:"Delivered by",notKnownYet:"Not known yet",trackOnline:"Track on the carrier's site",manageDelivery:"Manage delivery",trackLive:"Track live",openOrder:"Open order",openOrders:"Open your orders",opensInNewTab:"(opens in a new tab)",trackingNumber:"Tracking number",copy:"Copy",copyTrackingNumber:"Copy the tracking number",copied:"Copied.",copyFailed:"Couldn't copy automatically. The number is selected, so you can copy it yourself.",merchant:"Merchant",seller:"Sold by",parcelAppName:"Name in the Parcel app",orders:"Orders",references:"Shipment reference",items:"Items",expected:"Expected",nextAttempt:"Next attempt",timeWindow:"Time window",pickupPoint:"Pickup point",collectBy:"Collect by",typical:"typical",collectTypicalHint:"The carrier's usual time: its e-mail gave no day.",collectSoon:"Collect it soon: its carrier gives no time.",pickupMap:"Map",bringId:"Bring an ID.",pickupCode:"PIN or pickup code",showCode:"Show the code",counterHint:"Show it at the counter, or type it at the locker.",done:"Done",customs:"Customs",customsHeld:"Held at customs",customsPaid:"Customs paid",customsNothingDue:"No customs to pay",customsNothingDueShort:"Nothing to pay",payCustomsBy:"Pay customs by {date}",payCustomsHeldSince:"Pay customs, held since {date}",heldAtCustomsSince:"Held at customs since {date}",customsPayAmountBy:"Pay {amount} by {date}",customsPayAmount:"Pay {amount}",customsPayBy:"Pay by {date}",customsPay:"Payment needed",payCustoms:"Pay customs",payThrough:"Pay through {carrier}'s official site or app.",payThroughCarrier:"Pay through the carrier's official site or app.",share:"Share",shareTitle:"Share this parcel",shareNumber:"Include the tracking number",shareCode:"Include the PIN or pickup code",shareHint:"Only what's shown here is shared.",shared:"Shared.",shareFailed:"Couldn't share or copy automatically. The text is selected, so you can copy it yourself.",shareCollectFrom:"Collect from {date}",shareCollectBy:"Collect by {date}",shareAt:"At {place}",shareExpected:"Expected {date}",notReceived:"Not received?",notReceivedTitle:"Message for the shop or the carrier",notReceivedHint:"Nothing is sent: copy it into a message to the shop or the carrier.",notReceivedHello:"Hello,",notReceivedOrder:"My order {orders} from {shop}",notReceivedOrderNoShop:"My order {orders}",notReceivedShop:"My {shop} parcel",notReceivedParcel:"My parcel",notReceivedSays:"{what} shows as delivered{when}, but I haven't received it.",notReceivedWhen:" on {when}",notReceivedLeft:" ({where})",notReceivedCarrier:"Carrier: {carrier}",notReceivedNumber:"Tracking number: {number}",notReceivedAsk:"Could you please look into it?",openEmail:"Open the e-mail",packagesInShipment:"Packages",showPackage:"Show package {name}",showParcel:"Show parcel {name}",parcelId:"Parcel ID",delivered:"Delivered",timeline:"Timeline",noTimeline:"No events yet.",homeTwice:"{note} twice",homeTimes:"{note} {count} times",provisional:"Provisional",provisionalHint:"Made from an order e-mail. It's completed when the shipping e-mail arrives.",archived:"Archived",private:"Private",loadingDetails:"Loading details\u2026",detailsError:"Couldn't load the details: {message}",retry:"Try again",notFound:"This parcel no longer exists.",parcelPrivate:"This parcel is private.",aiNotice:"Found by the local AI. Check the details, then confirm them.",aiFilledNotice:"Some details were filled in by the local AI. Check them, then confirm.",confirm:"Confirm",confirmLabel:"Confirm the details the local AI found",confirmFilledLabel:"Confirm the details the local AI filled in",mergedNotice:"Merged automatically ({reason}). Check that it's one parcel.",mergedNoticeNoReason:"Merged automatically. Check that it's one parcel.",mergedNoticeItems:"Merged automatically ({reason}), though its e-mails list different items. Check that it's one parcel.",mergedNoticeNoReasonItems:"Merged automatically, though its e-mails list different items. Check that it's one parcel.",inferredNotice:"Probably delivered: another parcel from this shop was delivered around the expected day. Undo if it hasn't arrived.",inferredQuietNotice:"Probably delivered: no news for three weeks. Undo if it hasn't arrived.",inferredShipmentNotice:"Probably delivered: another package of this shipment was delivered. Undo if it hasn't arrived.",markDelivered:"Mark delivered",editDate:"Edit date",checkAgain:"Check again",checkingAgain:"Checking\u2026",checkAgainHint:"Read this parcel's e-mails again, and let the local AI look for what's missing",checkAgainReadOne:"Read 1 e-mail again.",checkAgainReadMany:"Read {count} e-mails again.",checkAgainGoneOne:"1 e-mail is no longer in the mailbox.",checkAgainGoneMany:"{count} e-mails are no longer in the mailbox.",checkAgainFailedOne:"1 e-mail couldn't be downloaded or read; try again later.",checkAgainFailedMany:"{count} e-mails couldn't be downloaded or read; try again later.",checkAgainNoEmails:"This parcel has no e-mails to read again.",checkAgainQueuedOne:"The local AI is checking 1 e-mail.",checkAgainQueuedMany:"The local AI is checking {count} e-mails.",checkAgainSuggest:"What it finds waits under Needs review.",checkAgainAuto:"What it finds is added to this parcel.",checkAgainNothingForAi:"There was nothing for the local AI to fill in.",checkAgainAiOff:"The local AI is off.",mergeWith:"Merge with\u2026",split:"Split\u2026",archive:"Archive",actions:"Actions",mergeIntro:"Choose the parcel to merge into this one. Likely matches come first.",mergeChoose:"Parcel",mergeConfirm:"Merge",mergeChooseFirst:"Choose a parcel first.",mergeAnotherPackage:"Another package: {package}",mergeConflictQuestion:"These look like two packages: {first}, and {second}. Merge anyway?",mergeConflictSplit:"You can take it apart later with Split\u2026",mergeAnyway:"Merge anyway",packageDue:"due {date}",packageDelivered:"delivered {date}",dayToday:"today",dayTomorrow:"tomorrow",mergeSearch:"Search",mergeSearchPlaceholder:"Shop, item, order, number or carrier",mergeShowOlder:"Show older ({count})",mergeNoMatch:"No parcel matches the search.",noMergeCandidates:"There are no other parcels to merge with.",amazonTracking:"Amazon's tracking: delivered {when}",amazonTrackingAt:"Amazon's tracking: delivered {when} \xB7 {place}",amazonRulesOut:"Amazon's tracking rules this out: delivered at another time",amazonPointsElsewhere:"Amazon's tracking points to another package",numberTail:"No. {tail}",orderTail:"Order {tail}",splitIntro:"Choose what to move to a new parcel.",splitConfirm:"Split off",splitHint:"Choose at least one, but not all of them.",archiveQuestion:"Archive this parcel? It no longer counts as active.",dateEndBeforeStart:"The end date is before the start date.",dateEndWithoutStart:"Set a start date too.",windowEndBeforeStart:"The time window must end after it starts.",actionFailed:"That didn't work: {message}",dayAtTime:"{day} at {time}",originsTitle:"E-mails ({count})",originsAndUpdatesTitle:"E-mails and updates ({count})",originsHint:"What each e-mail and source said and added to this parcel, oldest first.",originEmail:"E-mail",originEdits:"Changed by hand",factShop:"Shop: {name}",factSeller:"Sold by {name}",factSentBy:"Sent by {name}",factShipment:"Shipment {n}/{total}",factCarrierNumber:"{carrier} No. {tail}",factReference:"Reference {tail}",factPickup:"Pickup: {place}",factName:"Name: {name}",originItems:"Items",originAiAll:"read by the local AI",originAiPart:"partly read by the local AI",originRepeats:"{count} more from {sender}",originRepeatsLatest:"latest: {said}",moveToNewParcel:"Move to a new parcel",moveToNewParcelLabel:"Move to a new parcel: {row}",removeFromParcels:"Remove from Parcels",removeFromParcelsLabel:"Remove from Parcels: {row}",splitBlockedNothingLeft:"Can't move: nothing else would be left in this parcel.",splitBlockedShared:"Can't move: it shares the tracking number or shipment with other e-mails here.",splitBlockedOther:"Can't move this one to a new parcel.",movedNotice:"Moved to a new parcel.",movedBackNotice:"Moved back into this parcel.",mergeUndoneNotice:"Merge undone.",removedNotice:"Removed from Parcels. It's listed under Filtered in Needs review.",removedGoneNotice:"Removed from Parcels. Nothing else was left in this parcel, so it's gone. Undo reads the e-mail again.",restoredNotice:"Restored. The e-mail was read again.",restoredElsewhereNotice:"Restored. The e-mail was read again into another parcel.",restoredReviewNotice:"Restored. The e-mail is no longer in the mailbox, so it waits under Needs review.",restoredNoParcelNotice:"Restored. The e-mail was read again, but it isn't part of a parcel now. Look under Needs review.",showOtherParcel:"Show",showOtherParcelLabel:"Show that parcel",removedFromParcel:"Removed from a parcel",addTitle:"Add parcel",addSubmit:"Add",addAlreadyTracked:"This number is already tracked; it stays as it is.",trackingRequired:"Enter a tracking number.",trackingInvalid:"Enter a tracking number of 5 to 40 letters and digits, with at least one digit.",returnBadge:"Return",privateReturn:"Private return",returnTo:"Return to {merchant}",returnPlain:"Return",returnPickup:"Return pickup",returnPickedUp:"Return picked up",returnReceived:"Received by the shop",returnStarted:"Return started",pickupOn:"pickup {date}",pickedUpOn:"picked up {date}",returnStartedOn:"started {date}",receivedByShopLabel:"received by the shop",pickupRuleEmail:"date from the e-mail",pickupRuleNextWorkingDay:"the e-mail says the next working day",pickupRuleAssumed:"usually the working day after the e-mail",returnDetails:"Return details",pickup:"Pickup",returnStartedDay:"Started",returnCarrier:"Carrier",returnSentBackFrom:"Original delivery",returnEmails:"E-mails",returnId:"Return ID",returnNotFound:"This return no longer exists.",returnHint:"Items you send back to a shop. Their parcel keeps its delivery; the return shows on its pickup day.",returnPickedUpAt:"Picked up",markPickedUp:"Mark picked up",undoPickedUpLabel:"Undo marking the return to {title} picked up",removeReturn:"Remove",removeReturnQuestion:"Remove this return? Its e-mails won't be read again, and a delivery worked out only from it is undone.",inferredReturnNotice:"Probably delivered: you're sending its items back. Undo if it hasn't arrived."},Bi={ordered:"Ordered",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",exception:"Problem with delivery",ready_for_pickup:"Ready for pickup",returned:"Returned to sender",cancelled:"Cancelled"},zi={neighbour:"with a neighbour",mailbox:"in the mailbox",door:"at the door",reception:"at reception",garage:"in the garage",locker:"in a locker"},Gt={order:"Order confirmation",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",ready_for_pickup:"Ready for pickup",delayed:"Delayed",customs:"Held at customs",return:"Returned to sender",customer_return:"Return pickup",cancelled:"Cancelled",code:"Delivery code",not_parcel:"Not about a parcel",unknown:"Unknown"},Wi={parser:"E-mail",ai:"Local AI",manual:"Added by hand",seventeentrack:"17TRACK",parcelapp:"Parcel app",inferred:"Inferred from another delivery",inferred_return:"Inferred from a return",inferred_shipment:"Inferred from another package",quiet:"No news for three weeks",home:"Home Assistant"},ji={doorbell:"Doorbell rang",camera:"Package seen",sensor:"Sensor triggered"},qi={unknown_sender:"Unknown sender",not_aligned:"The sender's domain isn't authenticated (DKIM/DMARC)",no_auth_header:"No authentication results in the e-mail",untrusted_authserv:"Authentication results from an unknown server",multiple_auth_results:"More than one set of authentication results, so it can't tell which is real",low_confidence:"Not sure about the details",unknown_format:"Unknown e-mail format",ai_suggestion:"Read by the local AI",ai_fill:"The local AI found details the parser missed",ai_unavailable:"The local AI wasn't available",ai_timeout:"The local AI took too long on this e-mail",ai_rejected:"The local AI's answer didn't pass the checks",restored:"Moved back from Filtered",payment_request:"A payment request from a carrier that never asks for payment online",order_news:"The shop names no package, and all the order's packages are still on their way"},Ki={not_a_mapping:"The answer isn't a JSON object. Nothing in it is used.",kind_invalid:"The kind is missing, or isn't a kind Parcels knows. Nothing in the answer is used.",merchant_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',carrier_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',order_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_point_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_code_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_invalid:"The field is neither a list nor a text.",order_numbers_invalid:"The field is neither a list nor a text.",items_invalid:"The field is neither a list nor a text.",tracking_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",order_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",items_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",tracking_invalid:"A tracking number isn't text, isn't 4 to 40 letters and digits (spaces, dashes and dots aside), or fails its carrier's format or check digit.",tracking_not_in_email:"A tracking number isn't in the e-mail, nor a miscopy of exactly one number in it.",tracking_is_order:"A tracking number is the order number: the e-mail labels it so, or the AI also gave it as an order number and its format doesn't name its carrier.",tracking_is_pickup_code:"The e-mail writes a tracking number only as a delivery or pickup code.",tracking_is_other_number:"The e-mail labels a tracking number as a phone, tax or bank number.",order_invalid:"An order number isn't text, has more than 60 characters, or doesn't have 3 to 40 letters and digits, at least one of them a digit.",order_not_in_email:"An order number isn't in the e-mail, nor a miscopy of exactly one number in it.",order_is_part:"An order number is only part of longer, hyphen- or slash-joined numbers, and not exactly one of them can be an order number.",order_is_tracking:"A tracking number whose format names its carrier was also given as an order number, which the e-mail calls it.",order_is_pickup_code:"The e-mail writes an order number only as a delivery or pickup code.",pickup_code_invalid:"The pickup code isn't text, has more than 20 characters, or isn't 3 or more letters and digits, spaces and hyphens aside.",pickup_code_not_in_email:"The pickup code isn't in the e-mail.",pickup_code_is_number:"The pickup code equals a tracking or order number.",pickup_point_invalid:"The pickup point isn't plain text, or has more than 120 characters.",merchant_invalid:"The merchant isn't plain text, or has more than 60 characters.",item_invalid:"An item isn't plain text.",carrier_unknown:"The carrier isn't text, or isn't a carrier Parcels knows.",carrier_not_in_email:"The carrier didn't send the e-mail, and the e-mail neither names it nor has a number whose format identifies it as that carrier's.",eta_start_unparsed:"A date can't be read.",eta_end_unparsed:"A date can't be read.",eta_start_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_before_start:"The last delivery day is before the first.",eta_not_delivery_date:"The date overlaps no delivery date in the e-mail, and it had passed when the e-mail arrived or the e-mail gives it as another date: a deadline, or an order, shipping, offer or replaced date.",eta_not_in_text:"The e-mail has no date, weekday or span at all. A delivery today, in an out-for-delivery e-mail, is allowed.",eta_is_mail_day:"In an order or shipping e-mail, the date is the day the e-mail arrived, and no delivery phrase in its subject or text gives that day, nor a sentence saying the customer receives the parcel that day.",window_start_unparsed:"A time can't be read.",window_end_unparsed:"A time can't be read.",window_end_before_start:"The time window doesn't end after it starts.",window_without_date:"A time window comes without a date.",not_parcel_has_tracking:"The answer says the e-mail isn't about a parcel, but gives a tracking number, or the e-mail has one whose format identifies it."},Gi={tracking_added_by_detector:"Parcels' own detector added a tracking number that the e-mail writes.",pickup_code_from_text:"The e-mail's only delivery or pickup code was used, as the answer gave none that the e-mail writes.",item_recommended:"Products the e-mail lists only under Buy again or Recommended for you were dropped.",item_is_number:"An item that was the parcel's tracking or order number, code or reference was dropped.",item_is_carrier_label:"In a carrier's e-mail, an item that only names the sender, the carrier or the shipper was dropped, such as Envios Exemplo in your Envios Exemplo package.",item_placeholder:"A generic placeholder given as an item, such as Item 1, was dropped.",item_fragment:"Pieces of a promotion or a footer given as items, such as Recomende or e ganhe, were dropped.",item_size_or_label:"A size alone, such as S or 38, or a label of the shop's item table, such as TAMANHO: Azul-M, given as an item was dropped.",kind_from_text:"The e-mail's words give a different status from the answer's, and theirs was used.",out_for_delivery_not_today:"Out for delivery, with a later delivery date and no such words in the e-mail, was read as in transit.",eta_dropped_for_kind:"A date was dropped, as no delivery is pending in e-mails of this kind.",eta_from_text:"The date by the e-mail's delivery words was used, as the answer gave another date or none.",order_moved_to_tracking:"An order number was the parcel's tracking number: in a carrier's e-mail, or given as both, as a number whose format names its carrier, while the e-mail doesn't call it an order.",order_from_text:"An order number was taken as the e-mail writes it: the whole joined number, or a miscopy repaired.",tracking_from_text:"A miscopied tracking number was replaced by the e-mail's own.",merchant_is_carrier:"The shop given was this e-mail's carrier, so it was dropped.",carrier_unproven:"The shop, such as Amazon, was given as the carrier without proof that it delivers, so the carrier was left empty.",merchant_from_sender_name:"A shop given as a domain was named from the sender's name.",merchant_from_text:"A shop given as a domain was named from a line of the e-mail.",merchant_whole_words:"A shop's name cut in the middle of a word was completed: from the sender's name when that holds it, else from the e-mail's own words.",pickup_point_not_pickup:"An address the e-mail doesn't give as a pickup point was dropped.",pickup_point_generic:"A generic pickup point, such as a branch, was dropped."},Vi={tracking_number:"Tracking numbers",order_number:"Order numbers",reference:"References",code:"Codes and PINs",item:"Items",pickup_point:"Pickup points",name:"Names",address:"Addresses",email_address:"E-mail addresses",phone_number:"Phone numbers",postcode:"Postcodes",other_number:"Other numbers",link:"Links",image:"Images",attachment:"Attachments"},Yi={full:"One of your people, by the full name",ask:"Maybe one of your people: Parcels would ask",ambiguous:"Fits several of your people, or only an initial",other:"Someone who isn't one of your people",conflict:"Different people in different fields"},Qi={leak:"Some of its personal data would have stayed in the sample.",different_reading:"The sample didn't read the same as the e-mail.",number:"One of its numbers couldn't be replaced by a made-up one of the same format.",unreadable:"Parcels couldn't read the sample back.",unreadable_as_sent:"Parcels can't read this e-mail as it was sent: its text there is empty, or much shorter than in your mailbox."},tn={unreadable_as_sent:"Parcels can't read this e-mail as it was sent: its text as sent is empty."},rn={same_number:"same tracking number",same_merchant_eta:"same shop and delivery date",same_merchant_day:"same shop, delivered on the expected day",box_more:"same shop, expected the same day",same_merchant_domain:"the shop's tracked shipment followed its order",same_order:"same order",same_reference:"same shipment reference",amazon_tracking:"Amazon's tracking matches the carrier's times",parcel_switch:"the Parcel app switched Amazon's tracking to the carrier's number",relay:"the shop relayed the carrier's news"};function u(t,e){return t.replace(/\{(\w+)\}/g,(r,n)=>Object.hasOwn(e,n)?String(e[n]):r)}var gl=/^Validation error:\s*/,_l=/[.!?\u2026:;)\]"'\u201d\u2019]$/u;function Zi(t){let e=t.replace(gl,"").trim()||t.trim();return _l.test(e)?e:`${e}.`}function H(t){if(typeof t=="string"&&t.trim())return Zi(t);if(t&&typeof t=="object"){let e=t.message;if(typeof e=="string"&&e.trim())return Zi(e);let r=t.code;if(typeof r=="string"&&r.trim())return r}return i.unknownError}function Ji(t){return!!t&&typeof t=="object"&&t.translation_key==="not_allowed"}var bl=["a[href]","button:not([disabled])","input:not([disabled]):not([type='hidden'])","select:not([disabled])","textarea:not([disabled])","[tabindex]:not([tabindex='-1'])"].join(",");function yl(t){return[...t.querySelectorAll(bl)].filter(e=>!e.closest("[hidden], [inert]")&&e.getClientRects().length>0)}function Xi(t,e){if(t.key!=="Tab"||t.altKey||t.ctrlKey||t.metaKey)return;let r=yl(e),n=r[0],s=r[r.length-1];if(!n||!s){t.preventDefault(),e.focus();return}let o=e.getRootNode().activeElement,c=o instanceof HTMLElement&&e.contains(o)&&o!==e;t.shiftKey&&(!c||o===n)?(t.preventDefault(),s.focus()):!t.shiftKey&&(!c||o===s)&&(t.preventDefault(),n.focus())}var vl="parcels-error",es="parcels-open-parcel",ts="parcels-open-return",rs="parcels-test-email",W=class extends _e{static properties={hass:{attribute:!1},_open:{state:!0},_busy:{state:!0},_error:{state:!0}};_returnFocus=null;_pressedBackdrop=!1;_hadFocus=!1;_session=0;constructor(){super(),this.hass=void 0,this._open=!1,this._busy=!1,this._error=null}render(){return l`<dialog
      aria-labelledby="dialog-title"
      @close=${this._onClose}
      @keydown=${this._onKeyDown}
      @pointerdown=${this._onPointerDown}
      @click=${this._onClick}
    >
      ${this._open?this.renderContent():d}
    </dialog>`}renderContent(){return d}canLightDismiss(){return!this._busy}dialogClosed(){}handleEscape(){return!1}get isOpen(){return this._open}async showDialog(e){this._session+=1,this._returnFocus=e,this._open=!0,this._busy=!1,this._error=null,await this.updateComplete;let r=this._dialog();!r||!this._open||!this.isConnected||(r.open||r.showModal(),this.focusInDialog("[data-autofocus]"))}closeDialog(){let e=this._dialog();e?.open&&e.close(),this._finishClose(!0)}focusInDialog(e){let r=this.renderRoot.querySelector(`dialog ${e}`);return r?.focus(),r!==null}async focusAfterRender(e,r){await this.updateComplete,this._open&&!this.focusInDialog(e)&&r&&this.focusInDialog(r)}async runAction(e,r,n){if(this._busy)return;let s=this._session;this._busy=!0,this._error=null;try{await e(),this._open&&this._session===s&&r?.()}catch(a){let o=u(i.actionFailed,{message:H(a)});this._open&&this._session===s?n?n(o):this._error=o:this.dispatchEvent(new CustomEvent(vl,{detail:o}))}finally{this._session===s&&(this._busy=!1)}}disconnectedCallback(){super.disconnectedCallback(),this._finishClose(!1)}willUpdate(e){this._hadFocus=this._open&&!!this.shadowRoot?.activeElement}updated(e){this._hadFocus&&this._open&&!this.shadowRoot?.activeElement&&this.focusInDialog("[data-autofocus]"),this._hadFocus=!1}_dialog(){return this.renderRoot.querySelector("dialog")}_finishClose(e){if(!this._open)return;let r=this._returnFocus;this._returnFocus=null,this._open=!1,this._busy=!1,this._error=null,this._pressedBackdrop=!1,this.dialogClosed(),e&&r?.()}_onClose(e){let r=e.currentTarget;e.target===r&&!r.open&&this._finishClose(!0)}_onKeyDown(e){if(e.key==="Escape"&&this.handleEscape()){e.preventDefault(),e.stopPropagation();return}Xi(e,e.currentTarget)}_onPointerDown(e){this._pressedBackdrop=e.target===e.currentTarget}_onClick(e){let r=this._pressedBackdrop&&e.target===e.currentTarget;this._pressedBackdrop=!1,r&&this.canLightDismiss()&&this.closeDialog()}};var wl=/^(\d{4})-(\d{2})-(\d{2})$/,kl=/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)(?:[.,](\d+))?(Z|[+-]\d{2}(?::?\d{2})?)?$/i,xl=[31,28,31,30,31,30,31,31,30,31,30,31];function $l(t){return t%4===0&&t%100!==0||t%400===0}function Sl(t,e){return e===2&&$l(t)?29:xl[e-1]??0}function Qt(t){if(typeof t!="string")return null;let e=wl.exec(t);if(!e)return null;let r=Number(e[1]),n=Number(e[2]),s=Number(e[3]);return n<1||n>12||s<1||s>Sl(r,n)?null:{year:r,month:n,day:s}}function X(t){return Qt(t)!==null}function Vt(t){let e=Qt(t);if(!e)throw new RangeError(`Not a YYYY-MM-DD date: ${t}`);return e}function Yt({year:t,month:e,day:r}){let n=e<=2?t-1:t,s=Math.floor(n/400),a=n-s*400,o=(e+9)%12,c=Math.floor((153*o+2)/5)+r-1,p=a*365+Math.floor(a/4)-Math.floor(a/100)+c;return s*146097+p-719468}function Tl(t){let e=t+719468,r=Math.floor(e/146097),n=e-r*146097,s=Math.floor((n-Math.floor(n/1460)+Math.floor(n/36524)-Math.floor(n/146096))/365),a=n-(365*s+Math.floor(s/4)-Math.floor(s/100)),o=Math.floor((5*a+2)/153),c=a-Math.floor((153*o+2)/5)+1,p=o<10?o+3:o-9;return{year:s+r*400+(p<=2?1:0),month:p,day:c}}function Rl({year:t,month:e,day:r}){return`${String(t).padStart(4,"0")}-${String(e).padStart(2,"0")}-${String(r).padStart(2,"0")}`}function ee(t,e){return Rl(Tl(Yt(Vt(t))+e))}function Z(t,e){return Yt(Vt(e))-Yt(Vt(t))}function El(t){return((Yt(Vt(t))+3)%7+7)%7}function Te(t){return ee(t,-El(t))}function is(t){return Array.from({length:7},(e,r)=>ee(t,r))}function y(t,e){return t<e?-1:t>e?1:0}function ss(t,e){return y(t,e)>=0?t:e}function U(t){if(typeof t!="string")return null;let e=kl.exec(t.trim());if(!e)return null;let[,r,n,s,a]=e;if(!r||!n||!X(r))return null;let o=s?`.${s.slice(0,3).padEnd(3,"0")}`:"",c="Z";if(a&&a.toUpperCase()!=="Z"){let h=a.slice(1).replace(":","").padEnd(4,"0");c=`${a[0]}${h.slice(0,2)}:${h.slice(2,4)}`}let p=Date.parse(`${r}T${n}${o}${c}`);return Number.isNaN(p)?null:p}var ns=new Map;function Pl(t){let e=ns.get(t);if(!e){let r={calendar:"gregory",numberingSystem:"latn",year:"numeric",month:"2-digit",day:"2-digit"};try{e=new Intl.DateTimeFormat("en-US",{...r,timeZone:t})}catch{e=new Intl.DateTimeFormat("en-US",{...r,timeZone:"UTC"})}ns.set(t,e)}return e}function C(t,e){if(X(t))return t;let r=U(t);if(r===null)return null;let n="",s="",a="";for(let c of Pl(e).formatToParts(r))c.type==="year"?n=c.value:c.type==="month"?s=c.value:c.type==="day"&&(a=c.value);let o=`${n.padStart(4,"0")}-${s}-${a}`;return X(o)?o:null}function Al(t){return[...new Set(t)]}function as(t){return Al(t.split(/[\n,;]+/).map(e=>e.trim()).filter(Boolean))}function Cl(t){return t.split(/\r?\n/).map(e=>e.trim()).filter(Boolean)}var Ll=/[\s\-.\u00ad\u200b-\u200d\u2010-\u2015\u2060\u2212\ufeff]/g,Ol=/^[0-9A-Za-z]{9}_\d{1,2}$/;function os(t){let e=t.replace(Ll,"");return e?Ol.test(e)||/^[0-9A-Za-z]{5,40}$/.test(e)&&/\d/.test(e)?null:i.trackingInvalid:i.trackingRequired}function ve(t){let e=/^(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?$/.exec((t??"").trim());if(!e)return null;let r=Number(e[1]),n=Number(e[2]);return r>23||n>59?null:`${String(r).padStart(2,"0")}:${String(n).padStart(2,"0")}`}function ce(t){let e=t.trim();return e||null}function Nl(t,e){return e&&!t?i.dateEndWithoutStart:t&&e&&y(e,t)<0?i.dateEndBeforeStart:null}function Ml(t,e){let r=ve(t),n=ve(e);return r&&n&&n<=r?i.windowEndBeforeStart:null}function ls(t){return{eta_start:t.eta_start??"",eta_end:t.eta_end??"",window_start:ve(t.window_start)??"",window_end:ve(t.window_end)??""}}function Zt(t){let e=Nl(t.eta_start,t.eta_end);if(e)return{message:e,field:e===i.dateEndWithoutStart?"eta_start":"eta_end"};let r=Ml(t.window_start,t.window_end);return r?{message:r,field:"window_end"}:null}function ds(t,e){return{parcel_id:t,eta_start:ce(e.eta_start),eta_end:ce(e.eta_end),window_start:ve(e.window_start),window_end:ve(e.window_end)}}var cs="shipped";function nn(t){return{kind:t?.kind||cs,merchant:t?.merchant??"",carrier:t?.carrier??"",tracking_numbers:(t?.tracking_numbers??[]).join(", "),order_numbers:(t?.order_numbers??[]).join(", "),eta_start:t?.eta_start??"",eta_end:t?.eta_end??"",window_start:ve(t?.window_start)??"",window_end:ve(t?.window_end)??"",pickup_point:t?.pickup_point??"",pickup_code:t?.pickup_code??"",items:(t?.items??[]).join(`
`),reference:t?.reference??""}}function us(t){return{kind:t.kind.trim()||cs,merchant:ce(t.merchant),carrier:ce(t.carrier),tracking_numbers:as(t.tracking_numbers),order_numbers:as(t.order_numbers),eta_start:ce(t.eta_start),eta_end:ce(t.eta_end),window_start:ve(t.window_start),window_end:ve(t.window_end),pickup_point:ce(t.pickup_point),pickup_code:ce(t.pickup_code),items:Cl(t.items),reference:ce(t.reference)}}function ps(t){let e=t.tracking_number.trim();if(!e)return null;let r={tracking_number:e},n=ce(t.carrier);n&&(r.carrier=n);let s=ce(t.merchant);return s&&(r.merchant=s),t.private&&(r.private=!0),r}function sn(t,e){return t.length>0&&t.length<e}var Il="https://github.com/fratei/ha-parcels";function L(t,e){customElements.get(t)||customElements.define(t,e)}function Le(t,e,r){let n=window;Array.isArray(n.customCards)||(n.customCards=[]);let s=n.customCards;s.some(a=>a?.type===t)||s.push({type:t,name:e,description:r,preview:!0,documentationURL:Il})}var O=T`
  :host {
    display: block;
    color: var(--primary-text-color, #212121);
  }
  :host([hidden]),
  [hidden] {
    display: none !important;
  }
  :host([dark]) {
    color-scheme: dark;
  }
  :host(:dir(rtl)) .flip {
    transform: scaleX(-1);
  }

  .header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 12px;
    padding: 12px 16px 8px;
  }
  .title {
    flex: 1 1 auto;
    min-width: 0;
    margin: 0;
    font-size: var(--ha-card-header-font-size, 1.25rem);
    font-weight: 500;
    line-height: 1.3;
    overflow-wrap: anywhere;
  }
  .content {
    padding: 0 16px 16px;
  }
  .header + .content {
    padding-top: 4px;
  }
  .content:first-child {
    padding-top: 16px;
  }

  button {
    font: inherit;
    color: inherit;
  }
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    box-sizing: border-box;
    min-height: 36px;
    padding: 0 14px;
    border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    border-radius: 18px;
    background: transparent;
    color: var(--primary-color, #03a9f4);
    font-size: 0.875rem;
    font-weight: 500;
    line-height: 1.2;
    cursor: pointer;
    --mdc-icon-size: 18px;
  }
  .btn:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
  }
  .btn.primary {
    border-color: transparent;
    background: var(--primary-color, #03a9f4);
    color: var(--text-primary-color, #fff);
  }
  .btn.primary:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 85%, #000);
  }
  /* Reds that keep 4.5:1: as text on the card, light or dark, and under white text. */
  .btn.danger {
    color: var(--error-color, #db4437);
    color: color-mix(in srgb, var(--error-color, #db4437) 70%, var(--primary-text-color, #212121));
  }
  .btn.danger.primary {
    background: var(--error-color, #db4437);
    background: color-mix(in srgb, var(--error-color, #db4437) 85%, #000);
    color: var(--text-primary-color, #fff);
  }
  .btn.danger.primary:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--error-color, #db4437) 70%, #000);
  }
  .icon-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: none;
    width: 36px;
    height: 36px;
    padding: 0;
    border: none;
    border-radius: 50%;
    background: transparent;
    color: var(--secondary-text-color, #727272);
    cursor: pointer;
    --mdc-icon-size: 20px;
  }
  .icon-btn:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, currentColor 12%, transparent);
  }
  .link-btn {
    min-height: 24px;
    padding: 2px 4px;
    border: none;
    border-radius: 4px;
    background: none;
    color: var(--primary-color, #03a9f4);
    font-size: inherit;
    font-weight: 500;
    text-decoration: underline;
    cursor: pointer;
  }
  /* Links styled as buttons: the order page of a shop. */
  a.btn {
    text-decoration: none;
  }
  a.link-btn {
    display: inline-flex;
    align-items: center;
    box-sizing: border-box;
  }
  .btn:disabled,
  .icon-btn:disabled,
  .link-btn:disabled,
  [aria-disabled="true"] {
    opacity: 0.5;
    cursor: default;
  }
  a {
    color: var(--primary-color, #03a9f4);
  }
  :is(button, a, input, select, textarea, [tabindex]):focus-visible {
    outline: 2px solid var(--primary-color, #03a9f4);
    outline-offset: 2px;
  }

  input:not([type="checkbox"]),
  select,
  textarea {
    box-sizing: border-box;
    width: 100%;
    min-height: 40px;
    padding: 8px 10px;
    border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    border-radius: 8px;
    background: var(--card-background-color, var(--ha-card-background, #fff));
    color: var(--primary-text-color, #212121);
    font: inherit;
  }
  textarea {
    min-height: 80px;
    resize: vertical;
  }
  input[type="checkbox"] {
    flex: none;
    width: 18px;
    height: 18px;
    margin: 0;
    accent-color: var(--primary-color, #03a9f4);
  }
  [aria-invalid="true"] {
    border-color: var(--error-color, #db4437) !important;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }
  .field-label {
    font-size: 0.875rem;
    color: var(--secondary-text-color, #727272);
  }
  .hint {
    margin: 0;
    font-size: 0.8125rem;
    color: var(--secondary-text-color, #727272);
  }
  .check-row {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 36px;
    cursor: pointer;
  }
  .form-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr));
    gap: 12px;
  }
  .form-grid .wide {
    grid-column: 1 / -1;
  }
  .row-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 12px;
  }

  .badge {
    --badge-color: var(--secondary-text-color, #727272);
    display: inline-flex;
    flex: none;
    align-items: center;
    gap: 2px;
    box-sizing: border-box;
    min-height: 18px;
    padding: 0 6px;
    border: 1px solid color-mix(in srgb, var(--badge-color) 55%, transparent);
    border-radius: 9px;
    background: color-mix(in srgb, var(--badge-color) 18%, transparent);
    color: var(--primary-text-color, #212121);
    font-size: 0.6875rem;
    font-weight: 600;
    line-height: 16px;
    white-space: nowrap;
    --mdc-icon-size: 14px;
  }
  .badge.ai {
    --badge-color: var(--purple-color, #926bc7);
  }
  .badge.warning {
    --badge-color: var(--warning-color, #ffa600);
  }
  .badge.info {
    --badge-color: var(--info-color, #039be5);
  }
  /* The returns colour (RETURN_COLOR in returns.ts). */
  .badge.return {
    --badge-color: var(--pink-color, #e91e63);
  }

  .alert {
    --alert-color: var(--info-color, #039be5);
    display: flex;
    align-items: flex-start;
    gap: 8px;
    margin: 8px 0;
    padding: 8px 12px;
    border-inline-start: 4px solid var(--alert-color);
    border-radius: 8px;
    background: color-mix(in srgb, var(--alert-color) 12%, transparent);
    font-size: 0.875rem;
    overflow-wrap: anywhere;
    --mdc-icon-size: 20px;
  }
  .alert.error {
    --alert-color: var(--error-color, #db4437);
  }
  .alert.warning {
    --alert-color: var(--warning-color, #ffa600);
  }
  .alert .grow {
    flex: 1 1 auto;
    min-width: 0;
    align-self: center;
  }
  .alert .btn {
    flex: none;
    overflow-wrap: normal;
  }
  .alert .icon-btn {
    width: 28px;
    height: 28px;
    margin: -4px -6px -4px 0;
  }
  .banners {
    padding: 0 16px;
  }
  .banners:first-child {
    padding-top: 16px;
  }
  .banners .alert {
    margin: 0 0 8px;
  }
  .muted {
    color: var(--secondary-text-color, #727272);
  }
  .empty {
    margin: 0;
    padding: 12px 0;
    color: var(--secondary-text-color, #727272);
    text-align: center;
  }
  /* A choice among a few, as the week's filters: a pill that shows when it's on. */
  .filter-btn {
    min-height: 32px;
    padding: 0 12px;
    border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    border-radius: 16px;
    background: transparent;
    color: var(--primary-text-color, #212121);
    font-size: 0.8125rem;
    font-weight: 500;
    cursor: pointer;
  }
  .filter-btn:hover {
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
  }
  .filter-btn[aria-pressed="true"] {
    border-color: transparent;
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 18%, transparent);
    color: var(--primary-color, #03a9f4);
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    padding: 0;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
    border: 0;
  }
`,st=T`
  .chip {
    --chip-color: var(--secondary-text-color, #727272);
    display: flex;
    flex-direction: column;
    box-sizing: border-box;
    min-width: 0;
    border-inline-start: 4px solid var(--chip-color);
    border-radius: 8px;
    overflow: hidden;
    background: var(--secondary-background-color, #f2f2f2);
    background: color-mix(
      in srgb,
      var(--chip-color) 14%,
      var(--card-background-color, var(--ha-card-background, #fff))
    );
    color: var(--primary-text-color, #212121);
  }
  .chip.cont-before {
    border-start-start-radius: 0;
    border-end-start-radius: 0;
  }
  .chip.cont-after {
    border-start-end-radius: 0;
    border-end-end-radius: 0;
  }
  .chip.returned {
    border-inline-start-style: dashed;
    background: transparent;
    outline: 1px dashed var(--divider-color, rgba(0, 0, 0, 0.12));
    outline-offset: -1px;
  }
  .chip.returned .chip-title {
    color: var(--secondary-text-color, #727272);
    font-weight: 400;
  }
  /* A customer return: its icon says so without the colour; faded once done. */
  .chip.return .ret-icon {
    flex: none;
    color: var(--chip-color);
    --mdc-icon-size: 20px;
  }
  .chip.return.done {
    background: color-mix(
      in srgb,
      var(--chip-color) 6%,
      var(--card-background-color, var(--ha-card-background, #fff))
    );
  }
  .chip-main {
    display: flex;
    align-items: center;
    box-sizing: border-box;
    width: 100%;
    min-width: 0;
    min-height: 40px;
    margin: 0;
    padding: 4px 8px;
    border: none;
    border-radius: 0;
    background: none;
    color: inherit;
    font: inherit;
    text-align: start;
  }
  button.chip-main {
    cursor: pointer;
  }
  button.chip-main:focus-visible {
    outline-offset: -2px;
  }
  button.chip-main:hover {
    background: color-mix(in srgb, var(--chip-color) 12%, transparent);
  }
  .chip-row {
    display: flex;
    flex: 1 1 auto;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .chip-text {
    display: flex;
    flex: 1 1 auto;
    flex-direction: column;
    min-width: 0;
  }
  .chip-flag,
  .chip-title,
  .chip-meta,
  .chip-items {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  /*
   * Why it needs attention ("Late · expected Tue 14"), in a red that keeps
   * 4.5:1 on every chip colour, light or dark.
   */
  .chip-flag {
    font-size: 0.75rem;
    font-weight: 600;
    line-height: 1.3;
    color: var(--primary-text-color, #212121);
    color: color-mix(in srgb, var(--error-color, #db4437) 40%, var(--primary-text-color, #212121));
  }
  .chip-title {
    font-size: 0.875rem;
    font-weight: 500;
    line-height: 1.3;
  }
  .chip-line {
    display: flex;
    align-items: baseline;
    gap: 6px;
    min-width: 0;
  }
  .chip-meta {
    flex: 1 1 auto;
    min-width: 0;
    font-size: 0.75rem;
    line-height: 1.3;
    color: var(--secondary-text-color, #727272);
  }
  .chip-pin {
    flex: none;
    font-size: 0.75rem;
    font-weight: 600;
    line-height: 1.3;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .chip-items {
    font-size: 0.75rem;
    line-height: 1.3;
  }
  /* A box's orders: the names take the ellipsis, the "+N" stays (#48). */
  .chip-items.orders {
    display: flex;
    gap: 0.25em;
    min-width: 0;
  }
  .chip-orders {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .chip-more {
    flex: none;
  }
  .chip-title.unknown,
  .chip-items.unknown {
    color: var(--secondary-text-color, #727272);
    font-style: italic;
    font-weight: 400;
  }
  .chip-items.possibly {
    font-style: italic;
  }
  .cont {
    flex: none;
    color: var(--chip-color);
    font-weight: 700;
  }
  .check {
    flex: none;
    color: var(--success-color, #43a047);
    font-weight: 700;
  }
  .lock {
    flex: none;
    color: var(--secondary-text-color, #727272);
    --mdc-icon-size: 16px;
  }
  .merge-note {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 2px 4px;
    padding: 0 8px 4px;
    font-size: 0.75rem;
    --mdc-icon-size: 14px;
  }
  .merge-note ha-icon {
    color: var(--warning-color, #ffa600);
  }
  .merge-note .merge-label {
    flex: 1 1 auto;
    font-weight: 500;
  }
  .merge-note .merge-detail {
    color: var(--secondary-text-color, #727272);
    font-weight: 400;
    overflow-wrap: anywhere;
  }
`,Jt=T`
  :host([appearance="plain"]) ha-card {
    border: none;
    border-radius: 0;
    background: none;
    box-shadow: none;
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
  :host([appearance="plain"]) .header {
    padding: 0 0 8px;
  }
  :host([appearance="plain"]) .content,
  :host([appearance="plain"]) .header + .content,
  :host([appearance="plain"]) .content:first-child,
  :host([appearance="plain"]) .banners,
  :host([appearance="plain"]) .banners:first-child {
    padding: 0;
  }
  :host([appearance="plain"]) ha-card .chip {
    border-inline-start: none;
    border-radius: var(--parcels-row-radius, 16px);
    background: var(--parcels-row-background, var(--secondary-background-color, #f2f2f2));
  }
  :host([appearance="plain"]) ha-card .chip.returned {
    background: transparent;
  }
  :host([appearance="plain"]) ha-card .chip.return.done {
    background: color-mix(
      in srgb,
      var(--parcels-row-background, var(--secondary-background-color, #f2f2f2)) 50%,
      transparent
    );
  }
  :host([appearance="plain"]) ha-card .chip-main {
    min-height: 48px;
    padding: 8px 12px;
  }
  :host([appearance="plain"]) ha-card .chip-row {
    gap: 10px;
  }
  :host([appearance="plain"]) ha-card button.chip-main:hover {
    background: color-mix(in srgb, var(--primary-text-color, #212121) 6%, transparent);
  }
  :host([appearance="plain"]) ha-card button.chip-main:focus-visible {
    outline: 2px solid var(--parcels-accent, var(--primary-color, #03a9f4));
    outline-offset: -2px;
  }
  :host([appearance="plain"]) ha-card .merge-note {
    padding: 0 12px 8px;
  }
  :host([appearance="plain"]) ha-card .link-btn,
  :host([appearance="plain"]) ha-card a {
    color: var(--parcels-accent, var(--primary-color, #03a9f4));
  }
  :host([appearance="plain"]) ha-card :is(button, a, input, select, textarea, [tabindex]):focus-visible {
    outline-color: var(--parcels-accent, var(--primary-color, #03a9f4));
  }
  :host([appearance="plain"]) ha-card .chip.return .ret-icon {
    --mdc-icon-size: 24px;
  }
  .status-icon {
    flex: none;
    color: var(--chip-color);
    --mdc-icon-size: 24px;
  }
  /* On a light fill, the status colours alone are too faint: mixed with the text colour, they keep 3:1. */
  :host([appearance="plain"]:not([dark])) .status-icon {
    color: color-mix(in srgb, var(--chip-color) 60%, var(--primary-text-color, #212121));
  }
`,G=T`
  dialog {
    /* The screen edges the device keeps for itself (status bar, notch, home
       indicator): Home Assistant's values, which its apps set, else the browser's. */
    --parcels-inset-top: var(--safe-area-inset-top, env(safe-area-inset-top, 0px));
    --parcels-inset-right: var(--safe-area-inset-right, env(safe-area-inset-right, 0px));
    --parcels-inset-bottom: var(--safe-area-inset-bottom, env(safe-area-inset-bottom, 0px));
    --parcels-inset-left: var(--safe-area-inset-left, env(safe-area-inset-left, 0px));
    box-sizing: border-box;
    width: min(560px, calc(100vw - 32px - var(--parcels-inset-left) - var(--parcels-inset-right)));
    max-width: none;
    max-height: calc(100vh - 32px - var(--parcels-inset-top) - var(--parcels-inset-bottom));
    max-height: calc(100dvh - 32px - var(--parcels-inset-top) - var(--parcels-inset-bottom));
    padding: 0;
    border: none;
    border-radius: 16px;
    background: var(--ha-dialog-surface-background, var(--mdc-theme-surface, var(--card-background-color, #fff)));
    color: var(--primary-text-color, #212121);
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  }
  dialog[open] {
    display: flex;
    flex-direction: column;
  }
  dialog::backdrop {
    background: rgba(0, 0, 0, 0.45);
  }
  .dialog-header {
    display: flex;
    flex: none;
    align-items: flex-start;
    gap: 8px;
    padding: 16px 12px 8px 24px;
  }
  .dialog-heading {
    flex: 1 1 auto;
    min-width: 0;
  }
  .dialog-title {
    margin: 6px 0 0;
    font-size: 1.25rem;
    font-weight: 500;
    line-height: 1.3;
    overflow-wrap: anywhere;
  }
  .dialog-badges {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin-top: 6px;
  }
  .dialog-content {
    flex: 1 1 auto;
    min-height: 0;
    padding: 0 24px 16px;
    overflow: auto;
    overscroll-behavior: contain;
  }
  .dialog-actions {
    display: flex;
    flex: none;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 8px;
    padding: 12px 24px 20px;
    border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
  }
  .dialog-actions .spacer {
    flex: 1 1 auto;
  }
  .dialog-error,
  .dialog-status {
    flex: none;
    padding: 0 24px;
  }
  .dialog-error .alert,
  .dialog-status .alert {
    margin: 0 0 12px;
  }
  .section-title {
    margin: 16px 0 8px;
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--secondary-text-color, #727272);
  }
  /* Full screen on phones, held clear of the edges the device keeps, so that the
     header with the close button and the actions can always be reached. */
  @media (max-width: 600px), (max-height: 500px) {
    dialog {
      width: 100vw;
      height: 100vh;
      height: 100dvh;
      max-height: none;
      margin: 0;
      padding-top: var(--parcels-inset-top);
      padding-right: var(--parcels-inset-right);
      padding-bottom: var(--parcels-inset-bottom);
      padding-left: var(--parcels-inset-left);
      border-radius: 0;
    }
    .dialog-header {
      padding-left: 16px;
    }
    .dialog-content {
      padding: 0 16px 16px;
    }
    .dialog-actions {
      padding: 12px 16px 16px;
    }
    .dialog-error,
    .dialog-status {
      padding: 0 16px;
    }
  }
`;var hs={tracking_number:"",carrier:"",merchant:"",private:!1},an=class extends W{static properties={_form:{state:!0},_missingNumber:{state:!0},_notice:{state:!0}};static styles=[O,G,T`
      form {
        display: flex;
        flex-direction: column;
        gap: 12px;
        padding-top: 8px;
      }
      #tracking-number {
        font-family: var(--code-font-family, monospace);
      }
      .field-error {
        margin: 0;
        font-size: 0.8125rem;
        color: var(--error-color, #db4437);
      }
    `];constructor(){super(),this._form=hs,this._missingNumber=!1,this._notice=null}async open(e=null){this._form=hs,this._missingNumber=!1,this._notice=null,await this.showDialog(e)}canLightDismiss(){return!1}renderContent(){let e=this._form,r=this._missingNumber;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.addTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <form id="add-form" novalidate @submit=${this._submit}>
          <label class="field">
            <span class="field-label">${i.fieldTrackingNumber}</span>
            <input
              id="tracking-number"
              name="tracking_number"
              required
              autocomplete="off"
              autocapitalize="characters"
              spellcheck="false"
              data-autofocus
              .value=${z(e.tracking_number)}
              aria-invalid=${r?"true":"false"}
              aria-describedby=${r?"tracking-error":d}
              @input=${this._onInput}
            />
          </label>
          ${r?l`<p class="field-error" id="tracking-error">${i.trackingRequired}</p>`:d}
          <label class="field">
            <span class="field-label">${i.fieldCarrier}</span>
            <select name="carrier" @change=${this._onInput}>
              <option value="" ?selected=${e.carrier===""}>${i.carrierAuto}</option>
              ${Kt().map(n=>l`<option value=${n.id} ?selected=${e.carrier===n.id}>
                    ${n.name}
                  </option>`)}
            </select>
          </label>
          <label class="field">
            <span class="field-label">${i.fieldMerchant}</span>
            <input
              name="merchant"
              autocomplete="off"
              .value=${z(e.merchant)}
              @input=${this._onInput}
            />
          </label>
          <label class="check-row">
            <input
              type="checkbox"
              name="private"
              .checked=${z(e.private)}
              @change=${this._onInput}
            />
            <span>${i.fieldPrivate}</span>
          </label>
        </form>
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:d}
      <div class="dialog-status" role="status">
        ${this._notice?l`<div class="alert" data-add-notice>
              <ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._notice}</span>
            </div>`:d}
      </div>
      <div class="dialog-actions">
        ${this._notice?l`<button type="button" class="btn primary" data-add-done @click=${this.closeDialog}>
              ${i.close}
            </button>`:l`<button type="button" class="btn" @click=${this.closeDialog}>${i.cancel}</button>
              <button
                type="submit"
                form="add-form"
                class="btn primary"
                aria-disabled=${this._busy?"true":"false"}
              >
                ${i.addSubmit}
              </button>`}
      </div>
    `}_onInput(e){let r=e.currentTarget,n=r.name,s=r instanceof HTMLInputElement&&r.type==="checkbox"?r.checked:r.value;this._form={...this._form,[n]:s},this._notice=null,n==="tracking_number"&&this._missingNumber&&r.value.trim()&&(this._missingNumber=!1)}_submit(e){e.preventDefault();let r=this.hass;if(!r||this._busy)return;let n=ps(this._form);if(!n){this._missingNumber=!0,this.focusAfterRender("#tracking-number");return}let s=!1;this.runAction(async()=>{s=(await Xr(r,"add",n))?.already_tracked===!0},()=>{s?this._notice=i.addAlreadyTracked:this.closeDialog()})}};L("parcels-add-dialog",an);function Xt(t){let e=new Blob([t.content],{type:`${t.mime};charset=utf-8`}),r=URL.createObjectURL(e),n=document.createElement("a");n.href=r,n.download=t.filename,n.style.display="none",document.body.append(n),n.click(),n.remove(),setTimeout(()=>URL.revokeObjectURL(r),1e4)}function ms(){return globalThis.isSecureContext!==!1&&typeof navigator<"u"&&typeof navigator.clipboard?.writeText=="function"}function er(t){if(typeof navigator>"u"||typeof navigator.canShare!="function")return null;let e=new File([t.content],t.filename,{type:t.mime});try{return navigator.canShare({files:[e]})?e:null}catch{return null}}var Dl=/^parcels-\d{4}-\d{2}-\d{2}\.(?:csv|json)$/;function Fl(t=Hl()){try{return new Intl.NumberFormat(t[0]).formatToParts(1.5).find(r=>r.type==="decimal")?.value===","?";":","}catch{return","}}function Hl(){return typeof navigator>"u"?[]:navigator.languages?.length?navigator.languages:[navigator.language]}function Ul(t,e){if(typeof t!="object"||t===null)return null;let r=t;return typeof r.content!="string"||typeof r.count!="number"?null:{filename:typeof r.filename=="string"&&Dl.test(r.filename)?r.filename:`parcels.${e}`,mime:e==="csv"?"text/csv":"application/json",content:r.content,count:r.count}}var on=class extends W{static properties={_format:{state:!0},_separator:{state:!0},_archived:{state:!0},_file:{state:!0},_shareable:{state:!0},_outcome:{state:!0},_asText:{state:!0}};static styles=[O,G,T`
      .export-text {
        box-sizing: border-box;
        width: 100%;
        margin-top: 4px;
        font-family: var(--code-font-family, monospace);
        font-size: 0.8125rem;
        white-space: pre;
        user-select: text;
        -webkit-user-select: text;
      }
      .dialog-content > p {
        margin: 0 0 12px;
      }
      fieldset {
        margin: 0 0 12px;
        padding: 0;
        border: 0;
      }
      legend {
        margin-bottom: 4px;
        padding: 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .check-row input[type="radio"] {
        flex: none;
        width: 18px;
        height: 18px;
        min-height: 0;
        margin: 0;
        padding: 0;
        accent-color: var(--primary-color, #03a9f4);
      }
      fieldset .hint {
        margin-top: 2px;
      }
      .outcome:empty {
        display: none;
      }
    `];_request=0;constructor(){super(),this._format="csv",this._separator=Fl(),this._archived=!0,this._file=null,this._shareable=null,this._outcome="idle",this._asText=!1}async open(e=null){this._file=null,this._shareable=null,this._outcome="idle",await this.showDialog(e),await this._load()}dialogClosed(){this._file=null,this._shareable=null,this._outcome="idle",this._asText=!1,this._request+=1}async _load(){let e=this.hass;if(!e||!this.isOpen)return;this._request+=1;let r=this._request,n=this._format;this._file=null,this._shareable=null,this._outcome="idle",this._error=null;try{let s=await A(e,"export",{format:n,separator:this._separator,archived:this._archived});if(r!==this._request||!this.isOpen)return;let a=Ul(s,n);this._file=a,this._shareable=a?er(a):null,a===null&&(this._error=i.exportFailed)}catch(s){r===this._request&&this.isOpen&&(this._error=u(i.actionFailed,{message:H(s)}))}}_choose(e){e(),this._load()}renderContent(){let e=this._file,r=this._shareable!==null,n=ms(),s=e!==null;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.exportTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p class="hint">${i.exportIntro}</p>
        <fieldset>
          <legend>${i.exportFormat}</legend>
          ${this._radio("format","csv",i.exportCsv,this._format==="csv",()=>{this._format="csv"})}
          ${this._radio("format","json",i.exportJson,this._format==="json",()=>{this._format="json"})}
        </fieldset>
        ${this._format==="csv"?l`<fieldset aria-describedby="export-separator-hint">
              <legend>${i.exportSeparator}</legend>
              ${this._radio("separator",",",i.exportComma,this._separator===",",()=>{this._separator=","})}
              ${this._radio("separator",";",i.exportSemicolon,this._separator===";",()=>{this._separator=";"})}
              <p class="hint" id="export-separator-hint">${i.exportSeparatorHint}</p>
            </fieldset>`:d}
        <label class="check-row">
          <input
            type="checkbox"
            data-archived
            .checked=${this._archived}
            @change=${a=>this._choose(()=>{this._archived=a.currentTarget.checked})}
          />
          <span>${i.exportArchived}</span>
        </label>
        <p class="hint" role="status" data-ready>${this._readyText(e)}</p>
        <p class="hint outcome" role="status" data-outcome>${this._outcomeText(e)}</p>
        ${this._asText&&e&&!n?l`<label class="field-label" for="export-text">${i.exportTextLabel}</label>
              <textarea
                id="export-text"
                class="export-text"
                readonly
                rows="8"
                data-text
                @focus=${a=>a.currentTarget.select()}
                .value=${e.content.replace(/^\uFEFF/,"")}
              ></textarea>`:d}
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:d}
      <div class="dialog-actions">
        <button type="button" class="btn" @click=${this.closeDialog}>${i.close}</button>
        <span class="spacer"></span>
        ${r?l`<button
              type="button"
              class="btn"
              data-share
              aria-disabled=${s?"false":"true"}
              @click=${this._share}
            >
              <ha-icon icon="mdi:share-variant" aria-hidden="true"></ha-icon>${i.exportShare}
            </button>`:d}
        ${n?l`<button
              type="button"
              class="btn"
              data-copy
              aria-disabled=${s?"false":"true"}
              @click=${this._copy}
            >
              <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.exportCopy}
            </button>`:l`<button
              type="button"
              class="btn"
              data-show-text
              aria-expanded=${this._asText?"true":"false"}
              aria-disabled=${s?"false":"true"}
              @click=${()=>{this._file&&(this._asText=!this._asText)}}
            >
              <ha-icon icon="mdi:text-box-outline" aria-hidden="true"></ha-icon>${i.exportShowText}
            </button>`}
        <button
          type="button"
          class="btn primary"
          data-download
          data-autofocus
          aria-disabled=${s?"false":"true"}
          @click=${this._download}
        >
          <ha-icon icon="mdi:download" aria-hidden="true"></ha-icon>${i.exportDownload}
        </button>
      </div>
    `}_radio(e,r,n,s,a){return l`<label class="check-row">
      <input
        type="radio"
        name=${e}
        value=${r}
        data-choice=${`${e}:${r}`}
        .checked=${s}
        @change=${()=>this._choose(a)}
      />
      <span>${n}</span>
    </label>`}_readyText(e){return e===null?this._error?"":i.exportPreparing:e.count===1?i.exportReadyOne:u(i.exportReady,{count:e.count})}_outcomeText(e){switch(this._outcome){case"downloaded":return u(i.exportDownloaded,{filename:e?.filename??""});case"shared":return i.exportShared;case"copied":return i.exportCopied;case"copy-failed":return i.exportCopyFailed;case"share-failed":return i.exportShareFailed;default:return""}}_download(){let e=this._file;e&&(Xt(e),this._outcome="downloaded")}async _share(){let e=this._file,r=this._shareable;if(!(!e||!r)){this._outcome="idle";try{await navigator.share({files:[r],title:e.filename}),this._outcome="shared"}catch(n){n instanceof DOMException&&n.name==="AbortError"||(this._outcome="share-failed")}}}async _copy(){let e=this._file;if(e){this._outcome="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(e.content.replace(/^\uFEFF/,"")),this._outcome="copied"}catch{this._outcome="copy-failed"}}}};L("parcels-export-dialog",on);function ln(t){return typeof t=="string"&&t!==""?t:null}function Bl(t){let e=typeof t=="object"&&t!==null?t:{},r=ln(e.path),n=e.item_names===!0;return r?{path:r,url:ln(e.url),created:ln(e.created),item_names:n}:{path:null,url:null,created:null,item_names:n}}function zl(t,e){return t.path?t.url??`${e.replace(/\/+$/,"")}${t.path}`:null}var dn=class extends W{static properties={_feed:{state:!0},_asking:{state:!0},_copyState:{state:!0},_status:{state:!0}};static styles=[O,G,T`
      .dialog-content > p {
        margin: 0 0 12px;
      }
      .dialog-content > .hint {
        margin-bottom: 12px;
      }
      .link-label {
        display: block;
        margin-bottom: 4px;
      }
      .copy-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-bottom: 12px;
      }
      .copy-row input {
        flex: 1 1 100%;
        width: auto;
        min-width: 0;
        font-family: var(--code-font-family, monospace);
      }
      .copy-status:empty,
      .done:empty {
        display: none;
      }
      .copy-status {
        flex-basis: 100%;
      }
      .how {
        margin: 0 0 12px;
        padding-inline-start: 20px;
        font-size: 0.875rem;
      }
      .how li + li {
        margin-top: 4px;
      }
    `];constructor(){super(),this._feed=null,this._asking=null,this._copyState="idle",this._status=""}async open(e=null){this._reset(),await this.showDialog(e),await this._command("calendar_feed","[data-autofocus]")}dialogClosed(){this._reset()}_reset(){this._feed=null,this._asking=null,this._copyState="idle",this._status=""}_command(e,r,n=""){let s=this.hass;if(!s)return Promise.resolve();let a=null;return this.runAction(async()=>{a=await A(s,e)},()=>{this._feed=Bl(a),this._asking=null,this._copyState="idle",this._status=n,this.focusAfterRender(r)})}renderContent(){let e=this._feed;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.feedTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p>${i.feedIntro}</p>
        <p class="hint">${i.feedWhat}</p>
        ${e?this._renderItemNames(e):d}
        ${e===null?this._error?d:l`<p class="hint" role="status">${i.feedLoading}</p>`:e.path?this._renderLink(e):l`<p class="hint">${i.feedPrivacy}</p>`}
        <p class="hint done" role="status">${this._status}</p>
      </div>
      ${this._error?l`<div class="dialog-error">
              <div class="alert error" role="alert">
                <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
                <span class="grow">${this._error}</span>
              </div>
            </div>`:d}
      ${this._asking?this._renderAsking(this._asking):d}
      <div class="dialog-actions">${this._renderActions(e)}</div>
    `}_renderItemNames(e){return e.item_names?l`<div class="alert" data-item-names>
          <ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${i.feedItemsOn}</span>
        </div>`:l`<p class="hint" data-item-names>${i.feedItemsOff}</p>`}_renderLink(e){let r=typeof location>"u"?"":location.origin,n=zl(e,r)??"";return l`
      <label class="field-label link-label" for="feed-link">${i.feedLink}</label>
      <div class="copy-row">
        <input
          id="feed-link"
          readonly
          spellcheck="false"
          .value=${n}
          @focus=${s=>s.currentTarget.select()}
        />
        <button type="button" class="btn primary" data-copy data-autofocus @click=${this._copy}>
          <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.feedCopy}
        </button>
        <span class="copy-status hint" role="status">
          ${this._copyState==="copied"?i.feedCopied:this._copyState==="failed"?i.feedCopyFailed:""}
        </span>
      </div>
      ${e.url?d:l`<div class="alert warning">
              <ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${i.feedNoUrl}</span>
            </div>`}
      <p class="hint">${i.feedPrivacy}</p>
      <h3 class="section-title">${i.feedHowTitle}</h3>
      <ul class="how">
        <li>${i.feedHowApple}</li>
        <li>${i.feedHowGoogle}</li>
        <li>${i.feedHowOutlook}</li>
      </ul>
      <p class="hint">${i.feedReach}</p>
    `}_renderAsking(e){let r=e==="reset";return l`<div class="dialog-status">
      <div class="alert warning" role="group" aria-labelledby="feed-ask">
        <span class="grow" id="feed-ask"
          >${r?i.feedResetAsk:i.feedDeleteAsk}</span
        >
        <button type="button" class="btn" data-ask-cancel @click=${this._cancelAsking}>
          ${i.cancel}
        </button>
        <button
          type="button"
          class=${r?"btn primary":"btn danger primary"}
          data-ask-confirm
          aria-disabled=${this._busy?"true":"false"}
          @click=${r?this._resetLink:this._deleteLink}
        >
          ${r?i.feedReset:i.feedDelete}
        </button>
      </div>
    </div>`}_renderActions(e){let r=this._busy?"true":"false";return e?.path?l`<button
          type="button"
          class="btn danger"
          data-ask="delete"
          aria-disabled=${r}
          @click=${()=>this._ask("delete")}
        >
          ${i.feedDelete}
        </button>
        <button
          type="button"
          class="btn"
          data-ask="reset"
          aria-disabled=${r}
          @click=${()=>this._ask("reset")}
        >
          ${i.feedReset}
        </button>
        <span class="spacer"></span>
        <button type="button" class="btn" @click=${this.closeDialog}>${i.close}</button>`:l`<button type="button" class="btn" @click=${this.closeDialog}>
        ${i.close}
      </button>
      ${e?l`<button
              type="button"
              class="btn primary"
              data-create
              data-autofocus
              aria-disabled=${r}
              @click=${this._createLink}
            >
              ${i.feedCreate}
            </button>`:d}`}_ask(e){this._busy||(this._asking=e,this._status="",this.focusAfterRender("[data-ask-cancel]"))}handleEscape(){return this._asking===null?!1:(this._cancelAsking(),!0)}_cancelAsking(){let e=this._asking;this._asking=null,e&&this.focusAfterRender(`[data-ask="${e}"]`)}_createLink(){this._command("calendar_feed/create","[data-copy]")}_resetLink(){this._command("calendar_feed/reset","[data-copy]",i.feedResetDone)}_deleteLink(){this._command("calendar_feed/delete","[data-create]",i.feedDeleteDone)}async _copy(e){let r=e.currentTarget,n=this.renderRoot.querySelector("#feed-link"),s=n?.value;if(!s)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(s),this._copyState="copied";return}catch{}n.focus(),n.select();let a=!1;try{a=document.execCommand("copy")}catch{a=!1}this._copyState=a?"copied":"failed",a&&r.focus()}};L("parcels-feed-dialog",dn);function Wl(t){try{return Intl.DateTimeFormat.supportedLocalesOf([t]),t}catch{return"en"}}function jl(){let t=new Intl.DateTimeFormat(void 0,{hour:"numeric"}).resolvedOptions().hourCycle;return t==="h11"||t==="h12"}function de(t,e){let r=Wl(t?.locale?.language||t?.language||"en"),n=t?.locale?.time_format,s;n==="12"?s=!0:n==="24"?s=!1:n==="system"&&(s=jl());let a=t?.locale?.time_zone==="local"?void 0:e||t?.config?.time_zone||void 0;return{language:r,hour12:s,timeZone:a}}var fs=new Map;function le(t,e,r){let n=e.hour!==void 0||e.timeStyle!==void 0,s={...e,timeZone:r?"UTC":t.timeZone};n&&t.hour12!==void 0&&(s.hour12=t.hour12);let a=JSON.stringify([t.language,s]),o=fs.get(a);if(!o){try{o=new Intl.DateTimeFormat(t.language,s)}catch{o=new Intl.DateTimeFormat(t.language,{...s,timeZone:void 0})}fs.set(a,o)}return o}function rr(t){let e=Qt(t);return e?new Date(Date.UTC(e.year,e.month-1,e.day)):null}var nr={weekday:"short",day:"numeric",month:"short"},gs={day:"numeric",month:"short",year:"numeric"},we={dateStyle:"medium"};function v(t,e,r=nr){let n=rr(t);return n?le(e,r,!0).format(n):t}var ql={weekday:"short",day:"numeric"},Kl=/^en(?:-|$)/;function _s(t,e){let r=rr(t);if(!r)return t;let n=le(e,ql,!0);if(Kl.test(n.resolvedOptions().locale)){let s=n.formatToParts(r),a=s.find(c=>c.type==="weekday")?.value,o=s.find(c=>c.type==="day")?.value;if(a&&o)return`${a} ${o}`}return n.format(r)}function P(t,e,r,n=nr){let s=rr(t),a=rr(e);return!s||!a?[t,e].filter(Boolean).join(" \u2013 "):t===e?le(r,n,!0).format(s):le(r,n,!0).formatRange(s,a)}function tr(t,e){let r=/^(\d{1,2}):(\d{2})/.exec(t);if(!r)return t;let n=new Date(Date.UTC(1970,0,1,Number(r[1]),Number(r[2])));return le(e,{hour:"numeric",minute:"2-digit"},!0).format(n)}function j(t,e,r){return t&&e?`${tr(t,r)}\u2013${tr(e,r)}`:t?u(i.windowFrom,{time:tr(t,r)}):e?u(i.windowUntil,{time:tr(e,r)}):null}function N(t,e){if(!t)return"";let r=U(t);return r===null?t:le(e,{dateStyle:"medium",timeStyle:"short"},!1).format(r)}function bs(t,e,r){let n=U(t),s=U(e);return n===null||s===null||n===s?N(n===null?e:t,r):le(r,{dateStyle:"medium",timeStyle:"short"},!1).formatRange(Math.min(n,s),Math.max(n,s))}var Gl={year:"numeric",month:"2-digit",day:"2-digit"};function ys(t,e){let r=U(t);return r===null?"":le(e,Gl,!1).format(r)}var Vl={hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"};function Yl(t,e){return t%1e3!==0?!1:le({language:"en-GB",hour12:void 0,timeZone:e},Vl,!1).formatToParts(t).every(n=>n.type==="literal"||n.value==="00")}function ue(t,e){let r=t?U(t):null;if(r===null)return"";let n=le(e,nr,!1).format(r);return Yl(r,e.timeZone)?n:u(i.dayAtTime,{day:n,time:le(e,{timeStyle:"short"},!1).format(r)})}function ie(t,e,r=nr){let n=t?U(t):null;return n===null?"":u(i.dayTimeNotKnown,{day:le(e,r,!1).format(n)})}var ir="var(--secondary-text-color, #727272)",vs="var(--info-color, #039be5)",Ql="var(--warning-color, #ffa600)",Zl="var(--success-color, #43a047)",ws="var(--error-color, #db4437)",Jl="var(--purple-color, #926bc7)",ks={ordered:ir,shipped:vs,in_transit:vs,out_for_delivery:Ql,delivered:Zl,attempted:ws,exception:ws,ready_for_pickup:Jl,returned:ir,cancelled:ir},xs={ordered:"mdi:cart-outline",shipped:"mdi:truck-fast",in_transit:"mdi:truck-fast",out_for_delivery:"mdi:truck-delivery",delivered:"mdi:package-check",ready_for_pickup:"mdi:storefront",attempted:"mdi:alert-circle-outline",exception:"mdi:alert-circle-outline"};function pe(t){return t.status==="attempted"&&t.waiting===!0}function xt(t){return pe(t)?"ready_for_pickup":t.status}function $s(t){return(Object.hasOwn(xs,t)?xs[t]:void 0)??"mdi:package-variant-closed"}function at(t){return Object.hasOwn(ks,t)?ks[t]:ir}var Xl=new Set(["delivered","returned","cancelled"]);function Qe(t){return!Xl.has(t)}function Oe(t){if(typeof t!="string")return null;let e=t.trim();return e||null}function Ze(t){let e=t.trim();if(!/^[a-z0-9]+(?:[_-][a-z0-9]+)*$/.test(e))return e;let r=e.replace(/[_-]+/g," ");return r.charAt(0).toUpperCase()+r.slice(1)}function Je(t,e){let r=Oe(e);return r?Object.hasOwn(t,r)?t[r]??r:Ze(r):""}function $(t){let e=Oe(t.carrier_name);if(e)return e;let r=Oe(t.carrier);return!r||r==="other"?null:Object.hasOwn(Se,r)?Ui(r):Ze(r)}function x(t){return t.restricted?i.privateParcel:Oe(t.merchant)??Oe(t.name)??$(t)??Oe(t.tracking_number)??i.unnamedParcel}function Ss(t){let e=Oe(t.name),r=(t.carried_orders??0)>1;return e&&!r&&!t.restricted&&e!==x(t)?e:null}function Ts(t){return t.eta_source==="parcelapp"?Me(t.eta_source):null}function se(t){return Je(Bi,t)}function he(t){return t.status==="exception"&&t.customs!==null}function $t(t){return t?.settled?t.nothing_due?i.customsNothingDue:i.customsPaid:null}function Rs(t){return he(t)&&t.customs?.settled&&t.customs.nothing_due?i.customsNothingDueShort:J(t)}function cn(t){let e=(t??"").replace(/\s+/g," ").split(",")[0]?.trim();return e||null}function J(t){if(pe(t)){let e=cn(t.pickup_point);return e?u(i.waitingForPickupAt,{point:e}):i.waitingForPickup}if(he(t)){let e=$t(t.customs);return e||(t.customs?.payment?i.payCustoms:i.customsHeld)}return se(t.status)}function Ne(t){return Je(Gt,t)}function Me(t){return Je(Wi,t)}function Es(t){return Je(ji,t)}function Ps(t){switch(t.inferred_reason){case"quiet":return i.inferredQuietNotice;case"return":return i.inferredReturnNotice;case"shipment":return i.inferredShipmentNotice;default:return i.inferredNotice}}function St(t){return Je(qi,t)}function un(t,e){let r=Oe(e);return r&&Object.hasOwn(t,r)?t[r]??null:null}function sr(t){return un(Gi,t)}function ar(t){return un(Ki,t)}function or(t){return un(zi,t)}function pn(t,e){let r=t?.states?.[e]?.attributes?.friendly_name;return typeof r=="string"&&r.trim()?r.trim():null}function hn(t){return Je(rn,t)}function As(t,e){return t==="same_merchant_day"||t==="box_more"?Je(rn,e.status==="delivered"?"same_merchant_day":"box_more"):hn(t)}var te={weekday:"short",day:"numeric",month:"short",year:"numeric"};function mn(t,e){let r=t.available_from;return r&&e&&r>e&&pe(t)?r:null}function ed(t,e,r){let n=mn(t,e);return n?n===ee(e,1)?i.fromTomorrow:u(i.fromDate,{date:v(n,r,te)}):null}function Cs(t,e,r=""){let n=ed(t,r,e),s=pe(t)?[J(t),i.afterMissedDelivery,...n?[n]:[]].join(" \xB7 "):J(t),a=he(t)&&t.customs?.settled?t.customs.settled_at:null;if(a)return`${s} \xB7 ${u(i.sinceDate,{date:N(a,e)})}`;let o=t.status==="attempted"&&t.status_reported?i.reportedDate:i.sinceDate;if(t.status_undated){let c=t.status_timeless?ie(t.status_time,e,we):"";return`${s} \xB7 ${c?u(o,{date:c}):i.dateNotKnownInline}`}return t.status_time?`${s} \xB7 ${u(o,{date:N(t.status_time,e)})}`:s}function Ls(t,e){let r;if(t.delivered_undated)r=t.delivered_timeless&&ie(t.delivered_at,e,we)||i.dateNotKnown;else if(t.delivered_at)r=N(t.delivered_at,e);else return null;let n=or(t.left_at);return n?`${r} \xB7 ${n}`:r}function Os(t,e,r){let n=t.next_attempt;return n&&n>=e?v(n,r,te):null}function fn(t,e){return t.collect_by?v(t.collect_by,e,te):null}var Ns=["doorbell","camera","sensor"],Ms=["neighbour","mailbox","door","reception","garage","locker"],lr=["window_missed","late","stuck","delayed"];function gn(t,e){let r=[],n=new Map;for(let s of t){let a=e(s),o=a===null?void 0:n.get(a);if(o){o.push(s);continue}let c=[s];r.push(c),a!==null&&n.set(a,c)}return r}function _n(t,...e){return t.restricted||t.shipment_group===null?null:JSON.stringify([t.shipment_group,t.status,...e])}function ot(t,e){return t.id<e.id?-1:t.id>e.id?1:0}function dr(t){return gn(t,e=>_n(e)).map(e=>{let r=[...e].sort(ot);return{parcel:e.reduce((n,s)=>ot(s,n)<0?s:n),members:r}})}function td(t){return t.reduce((e,r)=>r!==null&&(e===null||r<e)?r:e,null)}function rd(t){return t.reduce((e,r)=>r!==null&&(e===null||r>e)?r:e,null)}function nd(t){let e=s=>lr.indexOf(s.reason),r=new Set,n=[];for(let s of t.flatMap(a=>a.attention).sort((a,o)=>e(a)-e(o)))r.has(s.reason)||(r.add(s.reason),n.push(s));return n}function Is(t,e){return e.length<2?t:{...t,window_start:td(e.map(r=>r.window_start)),window_end:rd(e.map(r=>r.window_end)),ai:e.some(r=>r.ai),ai_filled:e.some(r=>r.ai_filled),private:e.some(r=>r.private),has_code:e.some(r=>r.has_code),pickup_code:id(e),items:sd(t,e),auto_merged:e.find(r=>r.auto_merged)?.auto_merged??null,inferred:e.some(r=>r.inferred),awaiting_number:e.some(r=>r.awaiting_number),attention:nd(e)}}function id(t){let e=new Set;for(let r of t){let n=r.pickup_code?.trim();n&&e.add(n)}return e.size>0?[...e].join(", "):null}function sd(t,e){let r=[...t.items],n=new Set(r);for(let s of e)for(let a of s.items)n.has(a)||(n.add(a),r.push(a));return r}function Ds(t,e){let r=e.shipment_group;if(r===null||e.restricted)return[];let n=t.filter(s=>s.shipment_group===r&&!s.restricted).sort((s,a)=>(s.tracking_number??"").localeCompare(a.tracking_number??"","en",{numeric:!0})||ot(s,a));return n.length>1?n:[]}function I(t){let e=X(t.eta_start)?t.eta_start:null,r=X(t.eta_end)?t.eta_end:null,n=e??r;return n?{start:n,end:r&&y(r,n)>=0?r:n}:null}function ae(t){return Qe(t.status)}function lt(t){return t.status==="ready_for_pickup"||t.waiting}function ur(t,e){let r=U(t.status_time),n=U(e.status_time);return r!==n?r===null?1:n===null?-1:n-r:t.id<e.id?-1:t.id>e.id?1:0}function ad(t){return(t.status==="attempted"||t.status==="exception")&&U(t.status_time)!==null}function zs(t){return t.filter(e=>ae(e)&&!e.archived&&I(e)===null&&!ad(e)).sort(ur)}var od=7,ld=9999;function Fs(t){return t.replace(/[^0-9a-z]/gi,"").toUpperCase()}function Hs(t){return t.merchant?.trim().toLowerCase()??""}function cr(t,e){let r=t.delivered_undated&&!t.delivered_timeless;return t.status!=="delivered"||t.inferred||r?null:C(t.delivered_at,e)}function Us(t,e){let r=cr(t,e);if(r)return{start:r,end:r};let n=I(t);if(n)return n;let s=C(t.delivered_at??t.status_time,e);return s?{start:s,end:s}:null}function pr(t,e){return t.private!==e.private}function Ws(t,e,r){let n=(s,a)=>{let o=cr(s,r),c=C(a.shipped_at??a.ordered_at,r);return o!==null&&c!==null&&y(o,c)<0};return n(t,e)||n(e,t)}function bn(t,e,r){let n=Us(t,r),s=Us(e,r);return!n||!s?ld:y(n.end,s.start)<0?Z(n.end,s.start):y(s.end,n.start)<0?Z(s.end,n.start):0}function yn(t,{timeZone:e}){let r=new Set(t.order_numbers.map(Fs).filter(Boolean)),n=Hs(t),s=a=>a.order_numbers.some(o=>r.has(Fs(o)))?0:n&&Hs(a)===n?1:2;return(a,o)=>s(a)-s(o)||+!ae(a)-+!ae(o)||bn(t,a,e)-bn(t,o,e)||ur(a,o)}function dd(t,{today:e,timeZone:r}){if(t.archived||t.status==="cancelled")return!0;if(ae(t))return!1;let n=C(t.delivered_at??t.status_time,r);return n!==null&&Z(n,e)>od}function Bs(t){return(t??"").replace(/[^0-9a-z]/gi,"").toUpperCase()}function hr(t,e,r){let n=Bs(t.tracking_number),s=Bs(e.tracking_number);if(n&&s&&n!==s)return!0;let a=[en(t.carrier),en(e.carrier)];if((n||s)&&a[0]&&a[1]&&a[0]!==a[1])return!0;let o=[cr(t,r),cr(e,r)];return o[0]!==null&&o[1]!==null&&o[0]!==o[1]}function js(t,e,r,n=new Set){let s=[],a=[];for(let p of t){if(p.id===e.id||p.restricted)continue;(dd(p,r)||Ws(e,p,r.timeZone)?a:s).push(p)}s.sort(yn(e,r)),a.sort(ur);let o=p=>n.has(p.id)?2:hr(e,p,r.timeZone)?1:0,c=(p,h)=>o(p)-o(h);return{likely:s.sort(c),older:a.sort(c)}}function qs(t,e,r){return e.has(t)?"ruled_out":r.has(t)?"elsewhere":null}function Ks(t,e){let r=e.toLowerCase().split(/\s+/).filter(Boolean);return r.length?t.filter(n=>{let s=[n.merchant,$(n),n.tracking_number,...n.order_numbers,...n.items].filter(Boolean).join(" ").toLowerCase();return r.every(a=>s.includes(a))}):[...t]}function Gs(t){let e=new Map;for(let r of t??[]){let n=e.get(r.parcel.id)??[];for(let s of r.candidates)n.some(a=>a.id===s.id)||n.push(s);e.set(r.parcel.id,n)}return e}function vn(t,e){let r=[],n=new Set,s=(a,o,c)=>{n.has(o.id)||(n.add(o.id),r.push({suggestionId:a.id,parcel:o,candidateId:c,reason:a.reason}))};for(let a of t??[])if(a.parcel.id===e)for(let o of a.candidates)s(a,o,o.id);else a.candidates.some(o=>o.id===e)&&s(a,a.parcel,e);return r}function Vs(t,e,{timeZone:r}){let n=s=>bn(t,s.parcel,r);return e.filter(s=>!Ws(t,s.parcel,r)).sort((s,a)=>n(s)-n(a)||ur(s.parcel,a.parcel))}function Ys(t,e,r){return vn(t,e).map(n=>n.parcel).filter(n=>n.id!==r&&!n.archived&&!n.restricted&&n.status!=="cancelled"&&n.status!=="returned"&&(n.items.length>0||n.order_numbers.length>0))}function cd(t){let e=t.length>1,r=t.some(n=>n.candidateId===n.parcel.id);return t.length&&t.every(n=>n.reason==="same_reference")?r?i.possibleHintShipment:e?i.possibleHintStemMany:i.possibleHintStemOne:t.length&&t.every(n=>n.reason==="amazon_tracking")?r?e?i.possibleHintAmazonDeliveryMany:i.possibleHintAmazonDeliveryOne:e?i.possibleHintAmazonMany:i.possibleHintAmazonOne:t.length&&t.every(n=>n.reason==="same_order")?e?i.possibleHintSameOrderMany:i.possibleHintSameOrderOne:t.length&&t.every(n=>n.reason==="box_more")?r?i.possibleHintBoxMore:i.possibleHintBoxMoreOrder:r?e?i.possibleHintDeliveryMany:i.possibleHintDeliveryOne:e?i.possibleHintOrderMany:i.possibleHintOrderOne}function Qs(t){return t.reason==="same_merchant_day"||t.reason==="box_more"}function Zs(t){return t.length>0&&t.every(e=>e.reason==="box_more"&&e.candidateId===e.parcel.id)}var ud=new Set(["same_reference","amazon_tracking","same_order","box_more"]);function Js(t){let e=new Map;for(let r of t){let n=ud.has(r.reason)?r.reason:"",s=e.get(n);s?s.push(r):e.set(n,[r])}return[...e.values()].map(r=>({hint:cd(r),matches:r}))}var Xs="var(--pink-color, #e91e63)",dt="mdi:package-up",pd={email:i.pickupRuleEmail,next_working_day:i.pickupRuleNextWorkingDay,assumed:i.pickupRuleAssumed};function ea(t){let e=t?.replace(/\s+/g," ").trim();return e||null}function Ie(t,e){return t.received||t.picked_up!==null||y(t.day,e)<0}function ta(t,e){return!t.restricted&&t.pickup!==null&&!Ie(t,e)}function ra(t,e){return!t.restricted&&t.picked_up!==null&&!t.received&&y(t.day,e)>=0}function me(t){return t.restricted?i.privateReturn:ea(t.merchant)??i.unknownSeller}function wn(t){return t?pd[t]:null}function na(t){return t.restricted?null:$(t)}function Tt(t,e){return t.received?i.returnReceived:t.picked_up!==null?i.returnPickedUp:t.pickup===null?i.returnStarted:Ie(t,e)?i.returnPickedUp:i.returnPickup}function ia(t,e){let r=Tt(t,e),n=na(t);return n?`${r} \xB7 ${n}`:r}function sa(t,e,r){let n=t.restricted?null:ea(t.merchant),s=[t.restricted?i.privateReturn:n?u(i.returnTo,{merchant:n}):i.returnPlain],a=v(t.day,e),o=t.picked_up===null?"":ue(t.picked_up,e);if(o)s.push(u(i.pickedUpOn,{date:o}));else if(t.pickup===null)s.push(u(i.returnStartedOn,{date:a}));else if(Ie(t,r))y(t.day,r)<=0&&s.push(u(i.pickedUpOn,{date:a}));else{s.push(u(i.pickupOn,{date:a}));let h=wn(t.pickup_rule);h&&s.push(h)}t.received&&s.push(i.receivedByShopLabel);let c=na(t);c&&s.push(u(i.carrierIs,{carrier:c}));let p=ke(t);return p&&s.push(p),(t.private||t.restricted)&&s.push(i.privateLabel),s.join(", ")}function aa(t,e){return t.filter(r=>r.parcel_ids.includes(e))}function Re(t,e){let r=C(t.status_time,e.timeZone);switch(t.status){case"cancelled":return null;case"delivered":{let a=C(t.delivered_at,e.timeZone)??r;return a?{kind:"delivered",from:a,to:a}:null}case"returned":return r?{kind:"returned",from:r,to:r}:null;default:break}if(lt(t)){let a=r??e.today;return{kind:"pickup",from:a,to:ss(a,e.today)}}let{today:n}=e,s=I(t);return s?!t.archived&&y(s.end,n)<0?{kind:"late",from:n,to:n,expected:s.end}:{kind:"eta",from:s.start,to:s.end}:(t.status==="attempted"||t.status==="exception")&&r?!t.archived&&y(r,n)<0?{kind:"late",from:n,to:n,expected:r,since:!0}:{kind:"status",from:r,to:r}:null}function mr(t){return t.type==="parcel"?t.parcel.id:`return:${t.ret.id}`}function De(t){return t.type==="parcel"&&t.placement.kind==="late"}function oa(t){return t.window_start??t.window_end??"~"}function Xe(t,e){return t<e?-1:t>e?1:0}function hd(t,e){return Xe(oa(t.parcel),oa(e.parcel))||Xe(x(t.parcel).toLowerCase(),x(e.parcel).toLowerCase())||Xe(t.parcel.id,e.parcel.id)}function md(t,e){return Xe(me(t.ret).toLowerCase(),me(e.ret).toLowerCase())||Xe(t.ret.id,e.ret.id)}function fd(t,e){let r=t.startCol-e.startCol||Number(De(e))-Number(De(t))||e.endCol-e.startCol-(t.endCol-t.startCol)||(t.type===e.type?0:t.type==="parcel"?-1:1);return r||(t.type==="parcel"&&e.type==="parcel"?hd(t,e):t.type==="return"&&e.type==="return"?md(t,e):0)}function la(t,e,r,n,s=[]){let a=is(e),o=ee(e,6),c=[];for(let m of t){if(m.not_mine||m.archived&&!n.showArchived)continue;let f=Re(m,r);!f||y(f.to,e)<0||y(f.from,o)>0||c.push({type:"parcel",parcel:m,members:[m],placement:f,startCol:Math.max(0,Z(e,f.from)),endCol:Math.min(6,Z(e,f.to)),continuesBefore:y(f.from,e)<0,continuesAfter:y(f.to,o)>0,lane:0})}let p=gn(c,m=>_n(m.parcel,m.placement.kind,m.placement.from,m.placement.to,m.placement.expected??"",m.placement.since?"since":"")).map(m=>({...m.reduce((_,k)=>ot(k.parcel,_.parcel)<0?k:_),members:m.map(_=>_.parcel).sort(ot)}));for(let m of s){if(m.archived&&!n.showArchived||y(m.day,e)<0||y(m.day,o)>0)continue;let f=Z(e,m.day);p.push({type:"return",ret:m,day:m.day,startCol:f,endCol:f,continuesBefore:!1,continuesAfter:!1,lane:0})}p.sort(fd);let h=[];for(let m of[...p.filter(De),...p.filter(f=>!De(f))]){let f=a.map((k,F)=>F).slice(m.startCol,m.endCol+1),_=h.find(k=>f.every(F=>!k[F]));_||(_=a.map(()=>!1),h.push(_));for(let k of f)_[k]=!0;m.lane=h.indexOf(_)}let g=a.map((m,f)=>p.filter(_=>_.startCol<=f&&f<=_.endCol).sort((_,k)=>_.lane-k.lane));return{start:e,end:o,days:a,items:p,lanes:h.length,perDay:g,busy:g.map(m=>m.length>0)}}function da(t,e,r){let n=ee(e,6),s=Te(r.today)===e;return t.filter(a=>{if(!a.not_mine||a.restricted)return!1;let o=Re({...a,archived:!1},r);return o?y(o.to,e)>=0&&y(o.from,n)<=0:s&&ae(a)}).sort((a,o)=>Xe(x(a).toLowerCase(),x(o).toLowerCase())||Xe(a.id,o.id))}function fr(t,e){return t.attention.length>0||Re(t,e)?.kind==="late"}function ca(t,e){let r=new Set;for(let n of t)fr(n,e)&&r.add(n.shipment_group??n.id);return r.size}function ua(t,e,r){let n=new Set,s=null;for(let a of t){let o=Re(a,r);!o||y(o.from,e)<=0||!fr(a,r)||(n.add(a.shipment_group??a.id),(s===null||y(o.from,s)<0)&&(s=o.from))}return s===null?null:{count:n.size,first:s}}function kn(t){return t===null?i.stuckNoDays:t===1?i.stuckOne:u(i.stuckDays,{count:String(t)})}function pa(t,e){switch(t.reason){case"window_missed":{let r=j(t.window_start,t.window_end,e);return r?u(i.noticeWindowMissed,{window:r}):i.windowMissedLabel}case"late":{if(!t.expected)return i.lateGroup;let r=v(t.expected,e,te);return u(t.since?i.noticeLateSince:i.noticeLate,{date:r})}case"stuck":{let r=kn(t.days),n=ue(t.last_news,e);return n?u(i.noticeStuck,{stuck:r,when:n}):u(i.noticeStuckNoWhen,{stuck:r})}case"delayed":{let r=ue(t.at,e);return r?u(i.noticeDelayed,{when:r}):i.noticeDelayedNoWhen}}}function gr(t,e,r){return u(i.estimated,{date:P(t.start,t.end,e,r)})}function gd({low:t,high:e}){return t!==e?u(i.estimateDayRange,{low:String(t),high:String(e)}):t===0?i.estimateSameDay:t===1?i.estimateOneDay:u(i.estimateDays,{count:String(t)})}function ha(t,e){let r=String(t.samples),n=$(e)??i.estimateThisCarrier,s=t.scope==="shop_carrier"?u(i.estimateShopCarrier,{count:r,carrier:n}):t.scope==="carrier"?u(i.estimateCarrier,{count:r,carrier:n}):u(i.estimateShop,{count:r}),a=t.basis==="ordered"?i.estimateAfterOrder:i.estimateAfterShipping;return u(i.estimateReason,{deliveries:s,days:gd(t),after:a})}function _a(t,e,r){return e?.kind==="delivered"||e?.kind==="returned"||e?.kind==="late"||he(t)?null:j(t.window_start,t.window_end,r)}var ba={day:"numeric",month:"short"};function ya(t,e){return t?.kind!=="late"||!t.expected?null:Z(t.expected,t.from)<=6?_s(t.expected,e):v(t.expected,e,ba)}function _d(t,e){let r=ya(t,e);return r&&u(t?.since?i.lateSince:i.lateExpected,{date:r})}function bd(t,e){let r=ya(t,e);return r&&u(t?.since?i.lateSinceLabel:i.lateExpectedLabel,{date:r})}function va(t,e,r,n){let s=he(t)?null:n?bd(e,r):_d(e,r);if(s)return s;let a=t.attention[0];switch(a?.reason){case"window_missed":{let o=j(a.window_start,a.window_end,r);return o?u(n?i.windowMissedAtLabel:i.windowMissedAt,{window:o}):n?i.windowMissedLabel:i.windowMissed}case"late":{if(!a.expected)return i.lateGroup;let o=v(a.expected,r,ba),c=a.since?n?i.lateSinceLabel:i.lateSince:n?i.lateExpectedLabel:i.lateExpected;return u(c,{date:o})}case"stuck":return kn(a.days);case"delayed":return i.delayed;default:return null}}function wa(t,e,r){return va(t,e??null,r,!1)}function ka(t){return!t.restricted&&$(t)===null}function xa(t){return t!==void 0&&t>1?u(i.packages,{count:String(t)}):null}function Tn(t){return t.restricted?null:ut(t.merchant)??ut(t.name)}function ct(t){return t.restricted?i.privateParcel:Tn(t)??i.unknownSeller}function Rn(t){if(t.restricted)return null;let e=ut(t.pickup_code);return e?u(i.pin,{code:e}):null}function $a(t,e){let r=e.placement??null,n=[],s=$(t);if(s&&n.push(s),e.showStatus||he(t)){let p=e.showStatus?J(t):Rs(t);p&&n.push(p)}let a=xa(e.count);a&&n.push(a),e.showRange&&r&&r.from!==r.to&&n.push(P(r.from,r.to,e.locale));let o=_a(t,r,e.locale);o&&n.push(o);let c=e.showEstimate?Sa(t):null;return c&&n.push(gr(c,e.locale)),ka(t)&&n.push(i.carrierNotKnown),n.join(" \xB7 ")}function xn(t,e,r){let n=t.customs,s=$t(n);if(s)return s;if(n?.payment&&n.pay_by){let a=v(n.pay_by,r);return u(i.payCustomsBy,{date:n.pay_by_typical?`${a} (${i.typical})`:a})}return u(n?.payment?i.payCustomsHeldSince:i.heldAtCustomsSince,{date:e})}function ma(t,e,r){let n=r.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,s=C(t.status_time,n);return s?v(s,r):e}function Sa(t){return t.restricted||I(t)!==null?null:t.estimate}var yd=/^\d{1,3}\s*[x×]\s+/i,vd=/\s*(?:[,;(|[]|\s[-–—]\s)/,fa=8;function ut(t){if(typeof t!="string")return null;let e=t.replace(/\s+/g," ").trim();return e||null}function Ta(t){let e=t.replace(yd,""),r=e.search(vd);return(r>0?e.slice(0,r):e).trim()||t}function Ra(t){let e=Ta(t).split(" ").slice(0,3);for(;e.length>1&&e.join(" ").length>24;)e.pop();return e.join(" ")}function wd(t){let e=Ta(t).split(" "),r=e[0]??t;return r.length<4&&e.length>1?`${r} ${e[1]}`:r}function ke(t){if(t.restricted)return null;let e=(t.carried_orders??0)>1?ut(t.name??null):null;if(e)return e;let r=(t.items??[]).map(ut).filter(a=>a!==null);if(r.length===0)return null;if(r.length===1)return r[0]??null;let n=r.map(r.length===2?Ra:wd),s=n.slice(0,fa);return n.length>fa&&s.push("\u2026"),`${u(i.itemsCount,{count:String(r.length)})} \xB7 ${s.join(", ")}`}function Ea(t){let e=/^(.+;)\s*(\+\d+)$/su.exec(t);return e?.[1]&&e[2]?[e[1],e[2]]:null}function Pa(t){let e=(t.items??[]).map(ut).filter(s=>s!==null),r=e[0];if(t.restricted||r===void 0)return null;let n=Ra(r);return e.length>1?u(i.itemsMore,{name:n,count:String(e.length-1)}):n}function Aa(t){let e=t.length===1?t[0]:void 0;if(e!==void 0){let n=ke(e);return n?u(i.possibly,{items:n}):null}let r=[...new Set(t.map(Pa).filter(n=>n!==null))];return r.length?u(i.possibly,{items:r.join(i.possiblyOr)}):null}function Ca(t,e){let{locale:r}=e,n=e.placement??null,s=va(t,n,r,!0),a=s?[s,ct(t)]:[ct(t)],o=xa(e.count);o&&a.push(o);let c=$(t);c?a.push(u(i.carrierIs,{carrier:c})):ka(t)&&a.push(i.carrierNotKnownLabel);let p=J(t),h=n?v(n.from,r):"";switch(n?.kind){case"delivered":a.push(u(i.deliveredOn,{date:h}));break;case"returned":a.push(u(i.returnedOn,{date:h}));break;case"pickup":{let f=pe(t)?cn(t.pickup_point):null;a.push(f?u(i.waitingForPickupSince,{point:f,date:h}):u(i.readyForPickupSince,{date:h})),pe(t)&&a.push(i.afterMissedDelivery);break}case"status":a.push(he(t)?xn(t,h,r):u(i.statusOn,{status:p,date:h}));break;case"late":he(t)?a.push(xn(t,ma(t,h,r),r)):p&&a.push(p);break;case"eta":if(he(t)){a.push(xn(t,ma(t,h,r),r));break}p&&a.push(p),a.push(u(i.expectedOn,{date:P(n.from,n.to,r)}));break;default:{p&&a.push(p);let f=n?null:Sa(t);f&&a.push(u(i.estimatedOn,{date:P(f.start,f.end,r)}));break}}let g=_a(t,n,r);g&&a.push(g);let m=ke(t);if(m?a.push(m):e.possibly&&!t.restricted&&a.push(e.possibly),!t.restricted){t.ai?a.push(i.aiBadgeLabel):t.ai_filled&&a.push(i.aiFilledLabel),t.auto_merged&&a.push(i.autoMergedLabel),t.inferred&&a.push(i.inferredLabel),t.awaiting_number&&a.push(i.awaitingNumberLabel);let f=Rn(t);f?a.push(f):t.has_code&&a.push(i.hasCode)}return(t.private||t.restricted)&&a.push(i.privateLabel),e.continuesBefore&&a.push(i.continuesBefore),e.continuesAfter&&a.push(i.continuesAfter),a.join(", ")}function fe(t){let e=t?.trim();if(!e)return null;if(e.length<=6)return e;let r=e.replace(/[^0-9a-z_]/gi,""),n="",s=0;for(let a=r.length-1;a>=0&&s<5;a-=1){let o=r.charAt(a);n=o+n,o!=="_"&&(s+=1)}return`\u2026${n.replace(/^_+/,"")}`}var $n=3;function kd(t){let e=t.restricted?[]:t.senders??[];if(!e.length)return null;let r=e.slice(0,$n).map(n=>{let s=n.source!=="email",a=n.count<=1,o=s?a?i.candidateUpdate:i.candidateUpdates:a?i.candidateEmail:i.candidateEmails;return u(o,{count:String(n.count),name:n.name})});return e.length>$n&&r.push(u(i.candidateMore,{count:String(e.length-$n)})),r.join(", ")}function xd(t){let e=t.restricted?[]:t.senders??[],r=n=>n.source!=="email";return e.length&&e.every(r)?i.trackingNoItems:e.some(n=>n.carrier)&&e.every(n=>n.carrier||r(n))?i.carrierEmailsNoItems:i.itemsNotKnown}function $d(t,e){let r=t.delivered_at??t.status_time,n=t.delivered_at?t.delivered_undated:t.status_undated,s=t.delivered_at?t.delivered_timeless:t.status_timeless;if(n)return s&&ie(r,e)||i.dateNotKnownInline;if(!t.inferred){let c=ue(r,e);if(c)return c}let a=e.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,o=C(r,a);return o?P(o,o,e):null}function Rt(t,e){let r=t.amazon_tracking;if(!r)return null;let n=r.timeless?ie(r.delivered,e):ue(r.delivered,e);return n?r.place?u(i.amazonTrackingAt,{when:n,place:r.place}):u(i.amazonTracking,{when:n}):null}function pt(t,e){let r=[J(t)];if(ae(t)){let o=I(t);r.push(o?P(o.start,o.end,e):null,j(t.window_start,t.window_end,e))}else r.push($d(t,e));let n=[$(t)??i.carrierNotKnown],s=fe(t.tracking_number);s&&n.push(u(i.numberTail,{tail:s}));let a=fe(t.order_numbers[0]);return a&&n.push(u(i.orderTail,{tail:a})),{title:ct(t),when:r.filter(Boolean).join(" \xB7 "),carrier:n.join(" \xB7 "),items:ke(t),emails:kd(t),noItems:xd(t)}}function ga(t,e,r){return e&&t===e?i.dayToday:e&&Z(e,t)===1?i.dayTomorrow:P(t,t,r)}function _r(t,e,r){let n=$(t),s=fe(t.tracking_number),a=fe(t.order_numbers[0]),o=a?u(i.orderTail,{tail:a}):null,c=n??i.carrierNotKnown;s?c=n?`${n} ${s}`:s:o&&(c=n?`${n} \xB7 ${o}`:o);let p=e.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,g=t.status==="delivered"&&!t.delivered_undated?C(t.delivered_at,p):null;if(g)return`${c}, ${u(i.packageDelivered,{date:ga(g,r,e)})}`;let m=ae(t)?I(t):null;if(!m)return c;let f=m.start===m.end?ga(m.start,r,e):P(m.start,m.end,e);return`${c}, ${u(i.packageDue,{date:f})}`}function Et(t,e){let r=pt(t,e);return[r.title,r.items,r.carrier,r.when].filter(Boolean).join(" \xB7 ")}var Sn=3;function La(t){let e=t.slice(0,Sn).map(r=>{let n=Pa(r)??ct(r),s=fe(r.order_numbers[0]);return s?u(i.couldAlsoBeOrder,{items:n,tail:s}):n});return e.length?(t.length>Sn&&e.push(u(i.candidateMore,{count:String(t.length-Sn)})),u(i.couldAlsoBe,{list:e.join("; ")})):null}var En=2,br=50,Sd=3,Td={day:"numeric",month:"long",year:"numeric"};function At(t){return t.normalize("NFD").replace(/\p{M}+/gu,"").toLowerCase().replace(/\s+/g," ").trim()}function Na(t){return At(t).replace(/[\s\-\u2010-\u2015]+/g,"")}function Pn(t,e){return t.delivered_at&&!t.delivered_undated?C(t.delivered_at,e):t.eta_start?t.eta_start:t.status_time&&!t.status_undated?C(t.status_time,e):null}function Ma(t){if(t.restricted)return null;let e=ke(t);if(e)return e;let r=fe(t.tracking_number);return r?u(i.numberTail,{tail:r}):null}function An(t){let e=[];return t.not_mine?e.push(i.searchNotMine):t.archived&&e.push(i.archived),t.private&&e.push(i.private),e}function Pt(t){return t.filter(e=>typeof e=="string"&&e.trim()!=="")}function Rd(t,e,r){let n=Pt([t.eta_start,t.eta_end,t.delivered_at&&!t.delivered_undated?C(t.delivered_at,r):null]);return[...new Set(n)].flatMap(s=>[s,v(s,e,Td)])}function Ed(t,e,r){let n=[x(t),se(t.status),J(t),...An(t),...Rd(t,e,r)],s=t.restricted?[]:Pt([t.tracking_number,...t.order_numbers,...t.references]);return t.restricted||n.push(...Pt([t.merchant,t.seller,t.name,$(t)]),...Pt(t.items),...Pt([t.pickup_point]),...s),{parcel:t,day:Pn(t,r),text:At(n.join(`
`)),numbers:s.map(Na)}}var Oa=new WeakMap;function Pd(t,e,r){let n=`${e.language}|${r}`,s=Oa.get(t);if(s&&s.key===n)return s.entries;let a=t.map(o=>Ed(o,e,r));return Oa.set(t,{key:n,entries:a}),a}function Ad(t,e,r){return e.every(n=>t.text.includes(n))?!0:r.length>=Sd&&/\d/.test(r)&&t.numbers.some(n=>n.includes(r))}function Ia(t,e,r,n){let s=At(e);if(s.length<En)return[];let a=s.split(" "),o=Na(e);return Pd(t,r,n).filter(c=>Ad(c,a,o)).sort((c,p)=>c.day!==p.day?c.day===null?1:p.day===null?-1:y(p.day,c.day):c.parcel.id<p.parcel.id?-1:c.parcel.id>p.parcel.id?1:0).map(c=>c.parcel)}var Cd=500;function Da(t,e){return At(t).length<En?"":e===0?i.searchNone:e===1?i.searchOne:u(i.searchMany,{count:e})}var Cn=class extends W{static properties={parcels:{attribute:!1},locale:{attribute:!1},timeZone:{attribute:!1},_query:{state:!0},_announced:{state:!0}};static styles=[O,G,T`
      .search-field {
        width: 100%;
        box-sizing: border-box;
      }
      .results {
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .results li + li {
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .result {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        width: 100%;
        padding: 10px 4px;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        text-align: start;
        cursor: pointer;
      }
      .result:hover {
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 6%, transparent);
      }
      .result:focus-visible {
        outline: 2px solid var(--primary-color, #03a9f4);
        outline-offset: -2px;
      }
      .result-title {
        flex: 1 1 100%;
        font-weight: 500;
      }
      .result-line {
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
    `];onOpen=null;_announceTimer;constructor(){super(),this.parcels=[],this.locale=de(void 0),this.timeZone="UTC",this._query="",this._announced=""}async open(e=null){this._query="",this._announced="",await this.showDialog(e)}dialogClosed(){clearTimeout(this._announceTimer),this._query="",this._announced=""}disconnectedCallback(){super.disconnectedCallback(),clearTimeout(this._announceTimer)}get results(){return Ia(this.parcels,this._query,this.locale,this.timeZone)}renderContent(){let e=this.results,r=e.slice(0,br),n=Da(this._query,e.length);return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.searchTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <label class="field-label" for="search-query">${i.searchLabel}</label>
        <input
          id="search-query"
          class="search-field"
          type="search"
          autocomplete="off"
          spellcheck="false"
          enterkeyhint="search"
          aria-describedby="search-hint"
          aria-controls="search-results"
          data-autofocus
          .value=${this._query}
          @input=${this._onInput}
          @keydown=${this._onQueryKey}
        />
        <p class="hint" id="search-hint">${i.searchHint}</p>
        <p class="hint" data-count>${n}</p>
        <p class="sr-only" role="status">${this._announced}</p>
        <ul
          class="results"
          id="search-results"
          aria-label=${i.searchResults}
          @keydown=${this._onResultKey}
        >
          ${q(r,s=>s.id,s=>this._renderResult(s))}
        </ul>
        ${e.length>br?l`<p class="hint" data-more>${u(i.searchMore,{count:br})}</p>`:d}
      </div>
      <div class="dialog-actions">
        <button type="button" class="btn" @click=${this.closeDialog}>${i.close}</button>
      </div>
    `}_renderResult(e){let r=Pn(e,this.timeZone),n=J(e),s=r?`${n} \xB7 ${v(r,this.locale,we)}`:n,a=Ma(e);return l`<li>
      <button
        type="button"
        class="result"
        data-result=${e.id}
        @click=${o=>this._openResult(e,o.currentTarget)}
      >
        <span class="result-title">${x(e)}</span>
        <span class="result-line">${s}</span>
        ${a?l`<span class="result-line" data-detail>${a}</span>`:d}
        ${An(e).map(o=>l`<span class="badge">${o}</span>`)}
      </button>
    </li>`}_onInput(e){this._query=e.currentTarget.value,clearTimeout(this._announceTimer),this._announceTimer=setTimeout(()=>{this._announced=Da(this._query,this.results.length)},Cd)}_openResult(e,r){this.onOpen?.(e,r)}_resultButtons(){return[...this.renderRoot.querySelectorAll("button.result")]}_onQueryKey(e){if(e.key!=="ArrowDown")return;let r=this._resultButtons()[0];r&&(e.preventDefault(),r.focus())}_onResultKey(e){let r=this._resultButtons(),n=r.indexOf(e.target);if(n<0)return;let s;if(e.key==="ArrowDown")s=r[Math.min(n+1,r.length-1)];else if(e.key==="ArrowUp")s=n===0?this.renderRoot.querySelector("#search-query")??void 0:r[n-1];else if(e.key==="Home")s=r[0];else if(e.key==="End")s=r[r.length-1];else return;e.preventDefault(),s?.focus()}};L("parcels-search-dialog",Cn);var Ld=[3,12],Od=31,Nd="unknown",Md={month:"short",year:"numeric"};function ge(t){return typeof t=="number"&&Number.isInteger(t)&&t>=0?t:0}function Ln(t){return typeof t=="number"&&Number.isFinite(t)&&t>=0?t:null}function za(t){let e=typeof t=="object"&&t!==null?t:{};return{delivered:ge(e.delivered),inferred:ge(e.inferred),timed:ge(e.timed),typical_days:Ln(e.typical_days),slowest_days:Ln(e.slowest_days),promised:ge(e.promised),on_time:ge(e.on_time),early:ge(e.early),late:ge(e.late),on_time_percent:Ln(e.on_time_percent),missed:ge(e.missed),pickups:ge(e.pickups)}}function Fa(t,e){return Array.isArray(t)?t.flatMap(r=>{if(typeof r!="object"||r===null)return[];let n=r,s=n[e];if(typeof s!="string"||s==="")return[];let a=typeof n.name=="string"&&n.name!==""?n.name:null;return[{key:s,name:a,...za(n)}]}):[]}function Id(t){if(typeof t!="object"||t===null)return null;let e=t;return typeof e.from!="string"||typeof e.to!="string"?null:{from:e.from,to:e.to,months:ge(e.months),private_not_counted:ge(e.private_not_counted),total:za(e.total),carriers:Fa(e.carriers,"carrier"),shops:Fa(e.shops,"shop")}}function On(t,e){return t.name?t.name:t.key===Nd?e==="carriers"?i.statsUnknownCarrier:i.statsUnknownShop:t.key}function Ha(t,e){switch(e){case"typical":return t.typical_days;case"slowest":return t.slowest_days;case"on_time":return t.promised?t.on_time/t.promised:null;case"name":return null;default:return t[e]}}function Dd(t,e,r){let n=(s,a)=>On(s,r).localeCompare(On(a,r),void 0,{sensitivity:"base"});return[...t].sort((s,a)=>{if(e.key==="name")return e.descending?n(a,s):n(s,a);let o=Ha(s,e.key),c=Ha(a,e.key);return o===null||c===null?o===c?n(s,a):o===null?1:-1:o!==c?e.descending?c-o:o-c:n(s,a)})}function Ua(t){return t===null?"\u2014":t>=Od?i.statsDaysMore:t===1?i.statsDay:u(i.statsDays,{count:t})}function Fd(t){if(!t.promised)return"\u2014";let e=u(i.statsOnTimeOf,{count:t.on_time,total:t.promised});return t.on_time_percent===null?e:`${e} \xB7 ${u(i.statsPercent,{percent:t.on_time_percent})}`}var Hd=[{key:"delivered",label:()=>i.statsDelivered},{key:"typical",label:()=>i.statsTypical},{key:"slowest",label:()=>i.statsSlowest},{key:"on_time",label:()=>i.statsOnTime},{key:"early",label:()=>i.statsEarly},{key:"late",label:()=>i.statsLate},{key:"missed",label:()=>i.statsMissed},{key:"pickups",label:()=>i.statsPickups}];function Ba(t){return[t.delivered,Ua(t.typical_days),t.slowest_days===null?"\u2014":u(i.statsApprox,{value:Ua(t.slowest_days)}),Fd(t),t.promised?t.early:"\u2014",t.promised?t.late:"\u2014",t.missed,t.pickups]}var Nn=class extends W{static properties={locale:{attribute:!1},_months:{state:!0},_group:{state:!0},_sort:{state:!0},_stats:{state:!0},_overflows:{state:!0}};static styles=[O,G,T`
      .toggles {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        margin-bottom: 12px;
      }
      .toggles [role="group"] {
        display: flex;
        gap: 4px;
      }
      /* Wider than the dialog, the table scrolls sideways; shadows at the
         edges say there are more columns that way, as do the hint above it
         and the name column, which stays put. */
      .table-wrap {
        --parcels-surface: var(
          --ha-dialog-surface-background,
          var(--mdc-theme-surface, var(--card-background-color, #fff))
        );
        overflow-x: auto;
        max-width: 100%;
        min-width: 0;
        margin: 8px 0 12px;
        background:
          linear-gradient(to right, var(--parcels-surface) 30%, transparent) left / 32px 100%
            no-repeat local,
          linear-gradient(to left, var(--parcels-surface) 30%, transparent) right / 32px 100%
            no-repeat local,
          radial-gradient(farthest-side at 0 50%, rgba(0, 0, 0, 0.28), transparent) left /
            14px 100% no-repeat scroll,
          radial-gradient(farthest-side at 100% 50%, rgba(0, 0, 0, 0.28), transparent) right /
            14px 100% no-repeat scroll;
      }
      .table-wrap:focus-visible {
        outline: 2px solid var(--primary-color, #03a9f4);
        outline-offset: 2px;
      }
      .scroll-hint {
        display: flex;
        align-items: center;
        gap: 4px;
        margin: 4px 0 0;
      }
      table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.875rem;
      }
      th,
      td {
        padding: 6px 8px;
        text-align: end;
        white-space: nowrap;
        border-bottom: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      th:first-child,
      td:first-child {
        position: sticky;
        inset-inline-start: 0;
        z-index: 1;
        text-align: start;
        white-space: normal;
        min-width: 8rem;
        background: var(--parcels-surface);
      }
      th {
        font-weight: 500;
        color: var(--secondary-text-color, #727272);
      }
      th button {
        padding: 0;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        cursor: pointer;
      }
      tfoot td {
        font-weight: 500;
        border-bottom: 0;
      }
      .notes {
        margin: 0;
        padding-inline-start: 20px;
      }
      .notes li + li {
        margin-top: 4px;
      }
    `];_onResize=()=>this._measure();_request=0;constructor(){super(),this.locale=de(void 0),this._months=3,this._group="carriers",this._sort={key:"delivered",descending:!0},this._stats=null,this._overflows=!1}connectedCallback(){super.connectedCallback(),globalThis.addEventListener?.("resize",this._onResize)}disconnectedCallback(){globalThis.removeEventListener?.("resize",this._onResize),super.disconnectedCallback()}updated(e){super.updated(e),this._measure()}_measure(){let e=this.renderRoot?.querySelector?.(".table-wrap"),r=e?e.scrollWidth>e.clientWidth+1:!1;r!==this._overflows&&(this._overflows=r)}async open(e=null){this._stats=null,await this.showDialog(e),await this._load()}dialogClosed(){this._stats=null,this._request+=1}async _load(){let e=this.hass;if(!e||!this.isOpen)return;this._request+=1;let r=this._request;this._stats=null,this._error=null;try{let n=await A(e,"statistics",{months:this._months});if(r!==this._request||!this.isOpen)return;this._stats=Id(n),this._stats===null&&(this._error=i.statsFailed)}catch(n){r===this._request&&this.isOpen&&(this._error=u(i.actionFailed,{message:H(n)}))}}_setMonths(e){e!==this._months&&(this._months=e,this._load())}_sortBy(e){let r=this._sort;this._sort=r.key===e?{key:e,descending:!r.descending}:{key:e,descending:e!=="name"}}renderContent(){let e=this._stats;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.statsTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <div class="toggles">
          <div role="group" aria-label=${i.statsPeriod}>
            ${Ld.map(r=>l`<button
                type="button"
                class="filter-btn"
                data-months=${r}
                aria-pressed=${this._months===r?"true":"false"}
                @click=${()=>this._setMonths(r)}
              >
                ${r===3?i.statsLast3:i.statsLast12}
              </button>`)}
          </div>
          <div role="group" aria-label=${i.statsGroup}>
            ${["carriers","shops"].map(r=>l`<button
                type="button"
                class="filter-btn"
                data-group=${r}
                aria-pressed=${this._group===r?"true":"false"}
                @click=${()=>{this._group=r}}
              >
                ${r==="carriers"?i.statsCarriers:i.statsShops}
              </button>`)}
          </div>
        </div>
        ${e?this._renderStats(e):this._error?d:l`<p class="hint" role="status">${i.statsLoading}</p>`}
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:d}
      <div class="dialog-actions">
        <button type="button" class="btn" data-autofocus @click=${this.closeDialog}>
          ${i.close}
        </button>
      </div>
    `}_monthText(e){return v(`${e}-01`,this.locale,Md)}_renderStats(e){let r=this._group,n=Dd(r==="carriers"?e.carriers:e.shops,this._sort,r),s=e.total.delivered,a=u(s===1?i.statsSummaryOne:i.statsSummary,{count:s,from:this._monthText(e.from),to:this._monthText(e.to)}),o=e.private_not_counted;return l`<p class="hint" role="status" data-summary>
        ${a}${o?l` ${o===1?i.statsPrivateOne:u(i.statsPrivate,{count:o})}`:d}
      </p>
      ${n.length?this._renderTable(n,e.total,r):l`<p>${i.statsNone}</p>`}
      <ul class="notes hint">
        <li>${i.statsNoteOnTime}</li>
        <li>${i.statsNoteDays}</li>
        <li>${i.statsNoteCount}</li>
      </ul>`}_renderTable(e,r,n){let s=n==="carriers"?i.statsCarrier:i.statsShop;return l`${this._overflows?l`<p class="hint scroll-hint" data-scroll-hint>
            <ha-icon icon="mdi:gesture-swipe-horizontal" aria-hidden="true"></ha-icon>
            ${i.statsScrollHint}
          </p>`:d}
      <div class="table-wrap" role="region" aria-label=${i.statsTitle} tabindex="0">
      <table>
        <caption class="sr-only">
          ${i.statsTitle}
        </caption>
        <thead>
          <tr>
            ${this._header("name",s)}
            ${Hd.map(a=>this._header(a.key,a.label()))}
          </tr>
        </thead>
        <tbody>
          ${e.map(a=>l`<tr data-row=${a.key}>
              <th scope="row">${On(a,n)}</th>
              ${Ba(a).map(o=>l`<td>${o}</td>`)}
            </tr>`)}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">${i.statsAll}</th>
            ${Ba(r).map(a=>l`<td>${a}</td>`)}
          </tr>
        </tfoot>
      </table>
    </div>`}_header(e,r){let n=this._sort.key===e,s=n?this._sort.descending?"descending":"ascending":"none";return l`<th scope="col" aria-sort=${s}>
      <button
        type="button"
        data-sort=${e}
        title=${u(i.statsSortBy,{column:r})}
        @click=${()=>this._sortBy(e)}
      >
        ${r}${n?this._sort.descending?" \u2193":" \u2191":""}
      </button>
    </th>`}};L("parcels-stats-dialog",Nn);var et=Ae(class extends be{constructor(t){if(super(t),t.type!==re.ATTRIBUTE||t.name!=="class"||t.strings?.length>2)throw Error("`classMap()` can only be used in the `class` attribute and must be the only part in the attribute.")}render(t){return" "+Object.keys(t).filter(e=>t[e]).join(" ")+" "}update(t,[e]){if(this.st===void 0){this.st=new Set,t.strings!==void 0&&(this.nt=new Set(t.strings.join(" ").split(/\s/).filter(n=>n!=="")));for(let n in e)e[n]&&!this.nt?.has(n)&&this.st.add(n);return this.render(e)}let r=t.element.classList;for(let n of this.st)n in e||(r.remove(n),this.st.delete(n));for(let n in e){let s=!!e[n];s===this.st.has(n)||this.nt?.has(n)||(s?(r.add(n),this.st.add(n)):(r.remove(n),this.st.delete(n)))}return B}});function D(t){if(typeof t!="string")return null;let e=t.trim();if(!e)return null;let r;try{r=new URL(e)}catch{return null}return r.protocol!=="https:"||!r.hostname||r.username||r.password?null:r.href}var Wa={parcel:/^p_[0-9a-f]{1,64}$/,return:/^ret_[0-9a-f]{1,64}$/};function ja(t){return Object.hasOwn(Wa,t)}function qa(t){try{return decodeURIComponent(t.replaceAll("+"," "))}catch{return t}}function Ka(t){return t.replace(/^\?/,"").split("&").filter(e=>e!=="")}function Ga(t){let e=t.indexOf("=");return qa(e<0?t:t.slice(0,e))}function Va(t){for(let e of Ka(t)){let r=Ga(e);if(!ja(r))continue;let n=e.indexOf("="),s=n<0?"":qa(e.slice(n+1));if(Wa[r].test(s))return{kind:r,id:s}}return null}function Ya(t){let e=Ka(t),r=e.filter(n=>!ja(Ga(n)));return r.length===e.length?t:r.length?`?${r.join("&")}`:""}function yr(t){return`.chip[data-parcels~="${CSS.escape(t)}"] button.chip-main`}function Qa(t,e,r,n){let s=e?"true":"false";return l`<div class="merge-note">
    <ha-icon icon=${t.icon} aria-hidden="true"></ha-icon>
    <span class="merge-label"
      >${t.label}${t.detail?l` <span class="merge-detail">${t.detail}</span>`:d}</span
    >
    <button
      type="button"
      class="link-btn"
      aria-label=${t.undoLabel}
      aria-disabled=${s}
      @click=${r}
    >
      ${i.undo}
    </button>
    <button
      type="button"
      class="link-btn"
      aria-label=${t.keepLabel}
      aria-disabled=${s}
      @click=${n}
    >
      ${i.keep}
    </button>
  </div>`}function Ud(t,e,r){let n=r&&(t.tracking_number?.trim()??null)||null;return{title:n?`${e} ${n}`:e,detail:n}}function Bd(t,e,r){let{title:n,detail:s}=e;return Qa({icon:"mdi:call-merge",label:i.autoMerged,detail:s,undoLabel:u(i.undoMergeLabel,{title:n}),keepLabel:u(i.keepMergeLabel,{title:n})},r.busy,()=>r.onUndoMerge(t),()=>r.onKeepMerge(t))}function zd(t,e,r){let{title:n,detail:s}=e;return Qa({icon:"mdi:package-variant-closed-check",label:i.inferred,detail:s,undoLabel:u(i.undoInferredLabel,{title:n}),keepLabel:u(i.keepInferredLabel,{title:n})},r.busy,()=>r.onUndoInferred(t),()=>r.onKeepInferred(t))}function Wd(t,e,r){let{title:n}=e,s=D(t.order_link),a=r.onAddNumber;return l`<div class="merge-note" data-awaiting-number>
    <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
    <span class="merge-label">${i.awaitingNumber}</span>
    ${s?l`<a
          class="link-btn"
          href=${s}
          target="_blank"
          rel="noopener noreferrer"
          aria-label=${`${u(i.openOrderPageLabel,{title:n})} ${i.opensInNewTab}`}
          >${i.openOrderPage}</a
        >`:d}
    ${a?l`<button
          type="button"
          class="link-btn"
          aria-label=${u(i.addTrackingNumberLabel,{title:n})}
          @click=${o=>a(t,o.currentTarget)}
        >
          ${i.addTrackingNumber}
        </button>`:d}
  </div>`}var Mn="\xA0";function ht(t,e){let{locale:r}=e,n=e.placement??null,s=e.members&&e.members.length>1?e.members:[t],a=s.length>1,o=Is(t,s),c=x(o),p=Rn(o),h=ke(o),g=h===null&&!o.restricted?e.possibly??null:null,m=h!==null&&o.carried_orders>1?Ea(h):null,f=Ca(o,{locale:r,placement:n,count:s.length,continuesBefore:e.continuesBefore,continuesAfter:e.continuesAfter,possibly:g}),_=$a(o,{locale:r,placement:n,count:s.length,showStatus:e.showStatus,showRange:e.showRange,showEstimate:e.showEstimate}),k=wa(o,n,r),F={chip:!0,late:n?.kind==="late",attention:k!==null,"cont-before":e.continuesBefore===!0,"cont-after":e.continuesAfter===!0,returned:o.status==="returned"},S={...e.position,"--chip-color":at(xt(o))},Pe=l`<span class="chip-row" aria-hidden=${o.restricted?"true":d}>
    ${e.continuesBefore?l`<span class="cont">‹</span>`:d}
    ${e.statusIcon?l`<ha-icon class="status-icon" icon=${$s(xt(o))} aria-hidden="true"></ha-icon>`:o.status==="delivered"?l`<span class="check">✓</span>`:d}
    <span class="chip-text">
      ${k?l`<span class="chip-flag">${k}</span>`:d}
      <span class=${et({"chip-title":!0,unknown:!o.restricted&&Tn(o)===null})}
        >${ct(o)}</span
      >
      <span class="chip-line">
        <span class="chip-meta">${_||Mn}</span>
        ${p?l`<span class="chip-pin">${p}</span>`:d}
      </span>
      ${m?l`<span class="chip-items orders"
            ><span class="chip-orders">${m[0]}</span><span class="chip-more">${m[1]}</span></span
          >`:l`<span
            class=${et({"chip-items":!0,unknown:h===null&&g===null&&!o.restricted,possibly:g!==null})}
            >${h??g??(o.restricted?Mn:i.itemsNotKnown)}</span
          >`}
    </span>
    ${(o.ai||o.ai_filled)&&!o.restricted?l`<span class="badge ai">${i.aiBadge}</span>`:d}
    ${o.has_code&&!p&&!o.restricted?l`<ha-icon class="lock" icon="mdi:dialpad" title=${i.hasCode}></ha-icon>`:d}
    ${o.private||o.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:d}
    ${e.continuesAfter?l`<span class="cont">›</span>`:d}
  </span>`;return o.restricted?l`<div class=${et(F)} style=${ne(S)}>
      <div class="chip-main" title=${f}>
        <span class="sr-only">${f}</span>
        ${Pe}
      </div>
    </div>`:l`<div
    class=${et(F)}
    style=${ne(S)}
    data-parcel-id=${o.id}
    data-parcels=${s.map(K=>K.id).join(" ")}
  >
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${f}
      title=${f}
      @click=${K=>e.onOpen(t,K.currentTarget)}
    >
      ${Pe}
    </button>
    ${s.map(K=>{let rt=Ud(K,c,a);return l`${K.auto_merged?Bd(K,rt,e):d}${K.inferred?zd(K,rt,e):d}${K.awaiting_number&&!K.restricted?Wd(K,rt,e):d}`})}
  </div>`}function In(t){return`.chip[data-return-id="${CSS.escape(t)}"] button.chip-main`}function vr(t,e){let r=sa(t,e.locale,e.today),n=ke(t),s={chip:!0,return:!0,done:Ie(t,e.today)},a={...e.position,"--chip-color":Xs},o=l`<span class="chip-row" aria-hidden=${t.restricted?"true":d}>
    <ha-icon class="ret-icon" icon=${dt}></ha-icon>
    <span class="chip-text">
      <span class="chip-title">${me(t)}</span>
      <span class="chip-line">
        <span class="chip-meta">${ia(t,e.today)}</span>
      </span>
      <span class="chip-items">${n??Mn}</span>
    </span>
    ${t.private||t.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:d}
  </span>`;return t.restricted?l`<div class=${et(s)} style=${ne(a)}>
      <div class="chip-main" title=${r}>
        <span class="sr-only">${r}</span>
        ${o}
      </div>
    </div>`:l`<div class=${et(s)} style=${ne(a)} data-return-id=${t.id}>
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${r}
      title=${r}
      @click=${c=>e.onOpen(t,c.currentTarget)}
    >
      ${o}
    </button>
  </div>`}function Za(t,e){return e&&!t.restricted&&!t.archived&&ae(t)&&I(t)===null}function wr(t){return typeof t=="number"&&Number.isInteger(t)&&t>0?t:0}function Dn(t){let e=t!==null&&typeof t=="object"?t:{};return{read:wr(e.read),queued:wr(e.queued),gone:wr(e.gone),failed:wr(e.failed)}}function kr(t,e,r){return t<=0?null:t===1?e:u(r,{count:t})}function Ja(t,e){if(t.read+t.gone+t.failed===0)return i.checkAgainNoEmails;let r=[kr(t.read,i.checkAgainReadOne,i.checkAgainReadMany),kr(t.gone,i.checkAgainGoneOne,i.checkAgainGoneMany),kr(t.failed,i.checkAgainFailedOne,i.checkAgainFailedMany)];return t.queued>0?r.push(kr(t.queued,i.checkAgainQueuedOne,i.checkAgainQueuedMany),e.mode==="suggest"?i.checkAgainSuggest:i.checkAgainAuto):t.read>0&&r.push(e.enabled?i.checkAgainNothingForAi:i.checkAgainAiOff),r.filter(n=>n!==null).join(" ")}function E(t){return typeof t=="object"&&t!==null&&!Array.isArray(t)}function b(t){return typeof t=="string"?t:null}function R(t){return typeof t=="string"?t:""}function Y(t){return Array.isArray(t)?t.filter(e=>typeof e=="string"):[]}function w(t){return typeof t=="string"&&t!==""?t:null}function oe(t){return Number.isSafeInteger(t)&&t>0?t:0}function jd(t){return typeof t=="number"&&Number.isFinite(t)&&t>=0?t:null}function V(t,e){if(!Array.isArray(t))return[];let r=[];for(let n of t){let s=e(n);s!==null&&r.push(s)}return r}function qd(t){if(!E(t))return null;let e=D(t.url);return e?{url:e,order:b(t.order)}:null}function Kd(t){return t==="shop"||t==="return"||t==="shipment"||t==="quiet"?t:null}function Gd(t){return Ms.includes(t)?t:null}function Fe(t){return X(t)?t:null}function Ct(t){return t==="ai"||t==="manual"||t==="seventeentrack"||t==="parcelapp"?t:"parser"}function Vd(t){return typeof t=="string"&&t?Ct(t):null}function Yd(t){return!E(t)||!w(t.origin)?null:{origin:R(t.origin),at:R(t.at),reason:R(t.reason)}}function Qd(t){if(!E(t))return null;let e=w(t.delivered);return e?{delivered:e,timeless:t.timeless===!0,place:w(t.place)}:null}function Fn(t){return Number.isSafeInteger(t)&&t>=0?t:null}function Zd(t){return!E(t)||!lr.includes(t.reason)?null:{reason:t.reason,expected:Fe(t.expected),since:t.since===!0,days:Fn(t.days),last_news:w(t.last_news),window_start:w(t.window_start),window_end:w(t.window_end),at:w(t.at)}}function Jd(t){if(!E(t))return null;let e=Fe(t.start),r=Fe(t.end),n=Fn(t.low),s=Fn(t.high),a=t.basis==="shipped"||t.basis==="ordered"?t.basis:null,o=t.scope==="shop_carrier"||t.scope==="carrier"||t.scope==="shop"?t.scope:null;return!e||!r||r<e||n===null||s===null||n>s||!a||!o?null:{start:e,end:r,low:n,high:s,samples:oe(t.samples),basis:a,scope:o}}function Xd(t){if(!E(t))return null;let e=Fe(t.last_day);return e?{last_day:e,typical:t.typical===!0,report:t.report===!0}:null}function ec(t){if(!E(t))return null;let e=w(t.name);return e?{name:e,source:t.source==="seventeentrack"||t.source==="parcelapp"?t.source:"email",carrier:t.carrier===!0,count:Math.max(1,oe(t.count))}:null}var tc=/^\d{1,7}(?:\.\d{1,2})?$/,rc=/^[A-Z]{3}$/;function nc(t){if(!E(t))return null;let e=typeof t.amount=="string"&&tc.test(t.amount)?t.amount:null;return{payment:t.payment===!0,amount:e,currency:e&&typeof t.currency=="string"&&rc.test(t.currency)?t.currency:null,pay_by:Fe(t.pay_by),pay_by_typical:t.pay_by_typical===!0,settled:t.settled===!0,nothing_due:t.settled===!0&&t.nothing_due===!0,settled_at:t.settled===!0?b(t.settled_at):null}}function xr(t){if(!E(t))return null;let e=w(t.id);return e?{id:e,merchant:b(t.merchant),seller:b(t.seller),name:b(t.name),carried_orders:oe(t.carried_orders),carrier:b(t.carrier),carrier_name:b(t.carrier_name),tracking_number:b(t.tracking_number),tracking_url:b(t.tracking_url),manage_url:D(t.manage_url),live_url:D(t.live_url),order_links:V(t.order_links,qd),status:R(t.status),status_time:b(t.status_time),status_undated:t.status_undated===!0,status_timeless:t.status_timeless===!0,eta_start:b(t.eta_start),eta_end:b(t.eta_end),window_start:b(t.window_start),window_end:b(t.window_end),eta_source:Vd(t.eta_source),delivered_at:b(t.delivered_at),delivered_undated:t.delivered_undated===!0,delivered_timeless:t.delivered_timeless===!0,status_reported:t.status_reported===!0,next_attempt:Fe(t.next_attempt),waiting:t.waiting===!0,available_from:Fe(t.available_from),collect_by:Fe(t.collect_by),collect_by_typical:t.collect_by_typical===!0,collect_soon:t.collect_soon===!0,pickup_map_url:D(t.pickup_map_url),bring_id:t.bring_id===!0,customs:nc(t.customs),pay_url:D(t.pay_url),left_at:Gd(t.left_at),inferred:t.inferred===!0,inferred_reason:Kd(t.inferred_reason),delivered_by_hand:t.delivered_by_hand===!0,pickup_point:b(t.pickup_point),pickup_code:b(t.pickup_code),has_code:t.has_code===!0,order_numbers:Y(t.order_numbers),references:Y(t.references),items:Y(t.items),private:t.private===!0,owners:Y(t.owners),source:Ct(t.source),ai:t.ai===!0,ai_filled:t.ai_filled===!0,auto_merged:Yd(t.auto_merged),provisional:t.provisional===!0,archived:t.archived===!0,not_mine:t.not_mine===!0,origins:Y(t.origins),shipment_group:w(t.shipment_group),restricted:t.restricted===!0,senders:V(t.senders,ec),ordered_at:w(t.ordered_at),shipped_at:w(t.shipped_at),amazon_tracking:Qd(t.amazon_tracking),awaiting_number:t.awaiting_number===!0,order_link:D(t.order_link),attention:V(t.attention,Zd),estimate:Jd(t.estimate),return_window:Xd(t.return_window),return_reminder:t.return_reminder===!0,home_event_at:w(t.home_event_at),translated:typeof t.translated=="number"&&t.translated>0?Math.floor(t.translated):0,recipient:Xa(t.recipient),recipient_automatic:t.recipient_automatic===!0,recipient_answerable:t.recipient_answerable===!0,recipient_question:Xa(t.recipient_question)}:null}function Xa(t){return typeof t=="string"&&/^person\.[a-z0-9_]+$/.test(t)?t:null}function ic(t){return E(t)?{kind:R(t.kind),merchant:b(t.merchant),carrier:b(t.carrier),tracking_numbers:Y(t.tracking_numbers),order_numbers:Y(t.order_numbers),eta_start:b(t.eta_start),eta_end:b(t.eta_end),window_start:b(t.window_start),window_end:b(t.window_end),pickup_point:b(t.pickup_point),pickup_code:b(t.pickup_code),items:Y(t.items),amazon_shipment_id:b(t.amazon_shipment_id),reference:b(t.reference)}:null}function sc(t){if(!E(t))return null;let e=w(t.id);return e?{id:e,created:R(t.created),received:b(t.received),sender:R(t.sender),sender_domain:R(t.sender_domain),sender_org:R(t.sender_org),subject:R(t.subject),mailbox_owner:b(t.mailbox_owner),reason:R(t.reason),authenticated:t.authenticated===!0,trusted_sender:t.trusted_sender===!0,known_sender:t.known_sender===!0,free_mail:t.free_mail===!0,checks:oc(t.checks),fill:t.fill===!0,errors:eo(t.errors),notes:eo(t.notes),source:t.source==="ai"?"ai":"parser",suggestion:ic(t.suggestion)}:null}var ac=/^[a-z0-9_]{1,40}$/;function eo(t){if(!Array.isArray(t))return[];let e=t.filter(r=>typeof r=="string"&&ac.test(r));return[...new Set(e)]}function oc(t){if(!E(t))return null;let e=oe(t.headers),r=t.used;return{headers:e,servers:Array.isArray(t.servers)?t.servers.map(n=>typeof n=="string"?n:""):[],used:Number.isSafeInteger(r)&&r>=0&&r<e?r:null,dkim:R(t.dkim),dmarc:R(t.dmarc),spf:R(t.spf),originals:oe(t.originals)}}function lc(t){if(!E(t))return null;let e=w(t.id);return e?{id:e,created:R(t.created),received:b(t.received),sender:R(t.sender),sender_domain:R(t.sender_domain),subject:R(t.subject),removed:t.removed===!0}:null}function dc(t){if(!E(t))return null;let e=w(t.id),r=xr(t.parcel),n=V(t.candidates,xr);return!e||!r||!n.length?null:{id:e,reason:R(t.reason),merchant:b(t.merchant),day:X(t.day)?t.day:null,parcel:r,candidates:n}}function cc(t){return t==="suggest"||t==="auto"?t:"off"}function uc(t,e=Date.now()){let r=E(t)?t:{},n=w(r.time_zone)??"UTC",s=X(r.today)?r.today:C(new Date(e).toISOString(),n)??"1970-01-01";return{user_is_admin:r.user_is_admin===!0,ai_enabled:r.ai_enabled===!0,ai_mode:cc(r.ai_mode),ai_queue:oe(r.ai_queue),ai_queue_seconds:jd(r.ai_queue_seconds),dashboard_url:R(r.dashboard_url),seventeentrack:r.seventeentrack===!0,time_zone:n,today:s}}function pc(t){let e=E(t)?t:{};return{count:oe(e.count),senders:Y(e.senders).filter(Boolean),unnamed:oe(e.unnamed),newest:b(e.newest)}}function to(t){let e=E(t)?t:{};return{read:oe(e.read),failed:oe(e.failed),gone:oe(e.gone)}}function hc(t){if(!E(t))return null;let e=w(t.domain);return e?{domain:e,updated:b(t.updated)}:null}function ro(t){let e=E(t)?t:{};return{domain:R(e.domain),rechecking:oe(e.rechecking)}}function no(t,e=Date.now()){let r=E(t)?t:{};return{parcels:V(r.parcels,xr),returns:V(r.returns,gc),review:V(r.review,sc),merge_suggestions:V(r.merge_suggestions,dc),filtered:V(r.filtered,lc),ignored_senders:V(r.ignored_senders,hc),unread_emails:pc(r.unread_emails),settings:uc(r.settings,e)}}function mc(t){return t==="email"||t==="next_working_day"||t==="assumed"?t:null}function fc(t){return E(t)?{time:b(t.time),label:R(t.label),source:Ct(t.source)}:null}function gc(t){if(!E(t))return null;let e=w(t.id);return!e||!X(t.day)?null:{id:e,merchant:b(t.merchant),carrier:b(t.carrier),carrier_name:b(t.carrier_name),tracking_number:b(t.tracking_number),tracking_url:b(t.tracking_url),day:t.day,pickup:X(t.pickup)?t.pickup:null,pickup_rule:mc(t.pickup_rule),started:b(t.started),received:t.received===!0,picked_up:b(t.picked_up),order_numbers:Y(t.order_numbers),items:Y(t.items),parcel_ids:Y(t.parcel_ids),emails:V(t.emails,fc),private:t.private===!0,owners:Y(t.owners),archived:t.archived===!0,restricted:t.restricted===!0}}function _c(t){return t==="inferred"||t==="inferred_return"||t==="inferred_shipment"||t==="quiet"||t==="home"?t:Ct(t)}function bc(t){if(!E(t))return null;let e={time:R(t.time),status:R(t.status),source:_c(t.source),label:R(t.label),translated:typeof t.translated=="string"&&t.translated.trim()?t.translated:null,undated:t.undated===!0,timeless:t.timeless===!0};if(t.status!=="home")return e;let r=Ns.find(n=>n===t.home);return r?{...e,source:"home",label:"",translated:null,undated:!1,timeless:!1,home:r}:null}function yc(t){return E(t)?{id:R(t.id),merchant:b(t.merchant),number:R(t.number),placed_at:b(t.placed_at),parcel_ids:Y(t.parcel_ids)}:null}function vc(t){if(!Array.isArray(t)||t.length!==2)return null;let[e,r]=t.map(oe);return e&&r&&e<=r?[e,r]:null}function wc(t){if(!E(t))return null;let e=w(t.id);return e?{id:e,label:R(t.label),source:Ct(t.source),sender_name:w(t.sender_name),name:w(t.name),time:b(t.time),status:w(t.status),kind:w(t.kind),event_time:w(t.event_time),undated:t.undated===!0,timeless:t.timeless===!0,dayless:t.dayless===!0,eta_start:X(t.eta_start)?t.eta_start:null,eta_end:X(t.eta_end)?t.eta_end:null,window_start:w(t.window_start),window_end:w(t.window_end),carrier:w(t.carrier),carrier_name:w(t.carrier_name),tracking_number:w(t.tracking_number),reference:w(t.reference),merchant:w(t.merchant),sent_by:w(t.sent_by),seller:w(t.seller),order_numbers:Y(t.order_numbers),items:Y(t.items),pickup_point:w(t.pickup_point),shipment:vc(t.shipment),email:t.email===!0,email_url:D(t.email_url),edits:t.edits===!0,part_of:w(t.part_of),split_blocked:w(t.split_blocked)}:null}function io(t){if(!E(t))return null;let e=xr(t.parcel);return e?{parcel:e,timeline:V(t.timeline,bc),orders:V(t.orders,yc),origins:V(t.origins,wc),contradicted:V(t.contradicted,w),elsewhere:V(t.elsewhere,w),merged_items_differ:t.merged_items_differ===!0}:null}var kc=6e4;function He(t){let e=t?.trim();return e||null}function xc(t,e){let r=[t,...e],n=r.find(p=>p.status||p.kind)??t,s=r.find(p=>p.eta_start||p.window_start||p.window_end)??t,a=r.find(p=>p.carrier||p.carrier_name)??t,o=p=>r.find(h=>h[p]!==null&&h[p]!=="")?.[p]??t[p],c=p=>[...new Set(r.flatMap(h=>h[p]))];return{...t,status:n.status,kind:n.kind,event_time:n.event_time,undated:n.undated,timeless:n.timeless,dayless:n.dayless,eta_start:s.eta_start,eta_end:s.eta_end,window_start:s.window_start,window_end:s.window_end,carrier:a.carrier,carrier_name:a.carrier_name,tracking_number:o("tracking_number"),reference:o("reference"),merchant:o("merchant"),sent_by:o("sent_by"),seller:o("seller"),pickup_point:o("pickup_point"),shipment:o("shipment"),name:o("name"),order_numbers:c("order_numbers"),items:c("items")}}function $c(t){return t.edits?i.originEdits:t.email?He(t.sender_name)??He(t.label)??i.originEmail:He(t.label)??Me(t.source)}function Sc(t,e){let r=[],s=(t.kind&&t.kind!=="unknown"&&t.kind!=="not_parcel"?Ne(t.kind):"")||(t.status?se(t.status):"");if(s){r.push(s);let o=t.event_time?U(t.event_time):null,c=t.time?U(t.time):null;t.undated?r.push(t.timeless&&ie(t.event_time,e)||i.dateNotKnownInline):o!==null&&(c===null||Math.abs(o-c)>=kc)&&r.push(ue(t.event_time,e))}if(t.eta_start){let o=P(t.eta_start,t.eta_end??t.eta_start,e);r.push(u(i.expectedOn,{date:o}))}let a=j(t.window_start,t.window_end,e);return a&&r.push(a),r.join(" \xB7 ")}function Tc(t){let e=[],r=He(t.sent_by),n=He(t.merchant);r&&e.push(u(i.factSentBy,{name:r})),n&&n!==r&&e.push(u(i.factShop,{name:n}));let s=He(t.seller);s&&e.push(u(i.factSeller,{name:s}));for(let g of t.order_numbers){let m=fe(g);m&&e.push(u(i.orderTail,{tail:m}))}if(t.shipment){let[g,m]=t.shipment;e.push(u(i.factShipment,{n:String(g),total:String(m)}))}let a=$(t),o=fe(t.tracking_number);a&&o?e.push(u(i.factCarrierNumber,{carrier:a,tail:o})):a?e.push(a):o&&e.push(u(i.numberTail,{tail:o}));let c=fe(t.reference);c&&e.push(u(i.factReference,{tail:c}));let p=He(t.pickup_point);p&&e.push(u(i.factPickup,{place:p}));let h=He(t.name);return h&&e.push(u(i.factName,{name:h})),e}function so(t,e){let r=new Set(t.map(a=>a.id)),n=new Map;for(let a of t)a.part_of&&a.part_of!==a.id&&r.has(a.part_of)&&n.set(a.part_of,[...n.get(a.part_of)??[],a]);let s=[];for(let a of t){if(a.part_of&&a.part_of!==a.id&&r.has(a.part_of))continue;let o=n.get(a.id)??[],c=xc(a,o),p=$c(c),h=null;a.source==="ai"?h="all":o.length&&(h="part"),s.push({ids:[a.id,...o.map(g=>g.id)],lead:a.id,header:p,when:ue(a.time,e),said:Sc(c,e),facts:Tc(c),items:c.items.filter(g=>g.trim()),ai:h,email:a.email,emailUrl:a.email_url,edits:a.edits,splitBlocked:a.split_blocked,sender:`${a.email?"email":a.source}:${p}`})}return s}function ao(t){let e=new Map,r=new Map;for(let a of t){if(!a.email||a.edits)continue;let o=e.get(a.sender),c=[...a.facts,...a.items.map(p=>`\0${p}`)];o&&c.every(p=>o.has(p))&&r.set(a.sender,[...r.get(a.sender)??[],a]),e.set(a.sender,new Set([...o??[],...c]))}let n=new Map;for(let a of r.values())if(a.length>=2)for(let o of a)n.set(o.lead,a);let s=[];for(let a of t){let o=n.get(a.lead);if(!o){s.push({type:"row",row:a});continue}let c=o[o.length-1];c.lead===a.lead&&s.push({type:"repeats",key:c.lead,header:a.header,rows:o,latest:c})}return s}function oo(t){let e=t.every(r=>r.email)?i.originsTitle:i.originsAndUpdatesTitle;return u(e,{count:String(t.length)})}function lo(t,e){let r=new Set(e);return t.filter(n=>r.has(n.lead)).flatMap(n=>n.ids)}function co(t){switch(t){case null:return null;case"nothing_left":return i.splitBlockedNothingLeft;case"shared_number":case"shared_shipment":return i.splitBlockedShared;default:return i.splitBlockedOther}}function uo(t,e,r){let n=t.parcels[0];return t.review!==null?{notice:"review",follow:null,show:null}:t.parcels.includes(e)?{notice:"restored",follow:null,show:null}:n===void 0?{notice:"noParcel",follow:null,show:null}:r?{notice:"restored",follow:n,show:null}:{notice:"elsewhere",follow:null,show:n}}function po(t){return!t.restricted&&(!t.private||t.owners.length>0)}function Rc(t,e,r){let n=Number(t);if(!t||!Number.isFinite(n))return null;if(!e)return t;try{return new Intl.NumberFormat(r.language,{style:"currency",currency:e}).format(n)}catch{return`${t} ${e}`}}function Hn(t,e){let r=$t(t);if(r)return r;if(!t.payment)return i.customsHeld;let n=Rc(t.amount,t.currency,e),s=t.pay_by?`${v(t.pay_by,e,te)}${t.pay_by_typical?` (${i.typical})`:""}`:null;return n&&s?u(i.customsPayAmountBy,{amount:n,date:s}):n?u(i.customsPayAmount,{amount:n}):s?u(i.customsPayBy,{date:s}):i.customsPay}function ho(t){return[...t.replace(/\s+/g,"")].join(" ")}function mo(t){let e=$(t);return e?u(i.payThrough,{carrier:e}):i.payThroughCarrier}function Ec(t,e){let r=j(t.window_start,t.window_end,e);if(t.customs)return Hn(t.customs,e);if(t.status==="delivered"&&t.delivered_at&&!t.delivered_undated)return`${se(t.status)} \xB7 ${N(t.delivered_at,e)}`;if(pe(t))return`${i.waitingForPickup} \xB7 ${i.afterMissedDelivery}`;let n=I(t);if(t.status==="out_for_delivery"||lt(t)||!n)return r?`${se(t.status)} \xB7 ${r}`:se(t.status);let s=u(i.shareExpected,{date:P(n.start,n.end,e,te)});return r?`${s} \xB7 ${r}`:s}function fo(t,e,r,n=""){let s=x(t),a=$(t),o=[a&&a!==s?`${s} \xB7 ${a}`:s,Ec(t,r)];t.pickup_point&&o.push(u(i.shareAt,{place:t.pickup_point}));let c=mn(t,n);if(c&&o.push(u(i.shareCollectFrom,{date:v(c,r,te)})),t.collect_by){let h=v(t.collect_by,r,te);o.push(u(i.shareCollectBy,{date:t.collect_by_typical?`${h} (${i.typical})`:h}))}let p=t.tracking_number?.trim();return e.number&&p&&o.push(`${i.trackingNumber}: ${p}`),e.code?.trim()&&o.push(`${i.pickupCode}: ${e.code.trim()}`),o.join(`
`)}function go(t,e){let r=t.merchant?.trim()||null,n=t.order_numbers.filter(g=>g.trim()).join(", "),s;n&&r?s=u(i.notReceivedOrder,{orders:n,shop:r}):n?s=u(i.notReceivedOrderNoShop,{orders:n}):s=r?u(i.notReceivedShop,{shop:r}):i.notReceivedParcel;let a="";t.delivered_at&&!t.delivered_undated&&(a=u(i.notReceivedWhen,{when:N(t.delivered_at,e)}));let o=or(t.left_at);o&&(a+=u(i.notReceivedLeft,{where:o}));let c=[i.notReceivedHello,"",u(i.notReceivedSays,{what:s,when:a})],p=$(t),h=t.tracking_number?.trim();return(p||h)&&c.push(""),p&&c.push(u(i.notReceivedCarrier,{carrier:p})),h&&c.push(u(i.notReceivedNumber,{number:h})),c.push("",i.notReceivedAsk),c.join(`
`)}var Pc=600;async function _o(t,e){try{if(navigator.clipboard?.writeText)return await navigator.clipboard.writeText(t),!0}catch{}e?.focus(),e?.select();try{return document.execCommand("copy")}catch{return!1}}var Ac={restored:i.restoredNotice,elsewhere:i.restoredElsewhereNotice,review:i.restoredReviewNotice,noParcel:i.restoredNoParcelNotice},bo={eta_start:"",eta_end:"",window_start:"",window_end:""},Cc=6;function Lc(t){return t.map((e,r)=>({entry:e,index:r,time:U(e.time)??-1/0})).sort((e,r)=>r.time-e.time||r.index-e.index).map(({entry:e})=>e)}function Oc(t,e){let r=[],n=new Map;for(let s of Lc(t)){if(!s.home){n=new Map,r.push(s);continue}let a=`${s.home} ${ys(s.time,e)}`,o=n.get(a);if(o)o.count+=1,o.first=s.time;else{let c={home:s.home,count:1,first:s.time,last:s.time};n.set(a,c),r.push(c)}}return r}function Un(t){let e=t.auto_merged;return e?JSON.stringify([t.id,e.origin,e.at]):null}var Bn=class extends W{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_parcelId:{state:!0},_details:{state:!0},_loading:{state:!0},_loadError:{state:!0},_loadPrivate:{state:!0},_mode:{state:!0},_copyState:{state:!0},_shareNumber:{state:!0},_shareCode:{state:!0},_shareState:{state:!0},_dateForm:{state:!0},_formError:{state:!0},_numberForm:{state:!0},_numberError:{state:!0},_mergeTarget:{state:!0},_mergeQuery:{state:!0},_mergeOlder:{state:!0},_mergeHint:{state:!0},_mergeAsk:{state:!0},_splitSelection:{state:!0},_pendingPrivate:{state:!0},_pendingReminder:{state:!0},_checking:{state:!0},_checkStatus:{state:!0},_originsOpen:{state:!0},_originals:{state:!0},_openFolds:{state:!0},_originNotice:{state:!0},_settledMerge:{state:!0}};static styles=[O,G,T`
      .alert-buttons {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 8px;
      }
      .merge-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        min-width: 0;
        margin: 8px 0 0;
        padding: 0;
        border: 0;
      }
      .merge-option {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        cursor: pointer;
      }
      .merge-option:has(input:checked) {
        border-color: var(--primary-color, #03a9f4);
        box-shadow: inset 0 0 0 1px var(--primary-color, #03a9f4);
      }
      .merge-option input {
        flex: none;
        width: 18px;
        height: 18px;
        margin: 1px 0 0;
        accent-color: var(--primary-color, #03a9f4);
      }
      .merge-lines {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        font-size: 0.875rem;
      }
      .merge-line {
        overflow-wrap: anywhere;
      }
      .merge-line.items {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .merge-hint {
        color: var(--error-color, #db4437);
      }
      .merge-line.ruled-out {
        display: flex;
        align-items: flex-start;
        gap: 4px;
        color: var(--error-color, #db4437);
        --mdc-icon-size: 16px;
      }
      .possible-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .possible-list + .hint {
        margin-top: 12px;
      }
      .possible-item {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
      }
      .possible-item .merge-lines {
        flex: 1 1 12rem;
      }
      .possible-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }
      .facts {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 8px 0 0;
      }
      .facts > div {
        display: grid;
        grid-template-columns: minmax(6rem, 32%) minmax(0, 1fr);
        gap: 12px;
        align-items: baseline;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .link {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-inline-start: 8px;
        --mdc-icon-size: 16px;
      }
      .copy-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .copy-row input {
        flex: 1 1 12rem;
        width: auto;
        min-width: 0;
        font-family: var(--code-font-family, monospace);
      }
      .copy-status:empty {
        display: none;
      }
      .counter {
        text-align: center;
        padding: 8px 0 16px;
      }
      .counter p {
        margin: 4px 0;
      }
      .counter-code {
        font-size: 3rem;
        font-weight: 600;
        letter-spacing: 0.15em;
        font-variant-numeric: tabular-nums;
        font-family: var(--code-font-family, monospace);
        overflow-wrap: anywhere;
        user-select: all;
      }
      .share-text {
        display: block;
        width: 100%;
        box-sizing: border-box;
        margin-top: 12px;
        font: inherit;
        resize: vertical;
      }
      .copy-status {
        flex-basis: 100%;
      }
      .switch-row {
        margin-top: 12px;
      }
      .origins > summary {
        cursor: pointer;
      }
      .recipient-hint {
        display: block;
        margin-top: 2px;
      }
      .origins > .hint {
        margin-bottom: 8px;
      }
      .origin-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .origin-list .origin-list {
        margin-top: 6px;
      }
      .origin {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        font-size: 0.875rem;
      }
      .origin .row-actions {
        margin-top: 6px;
      }
      .origin-line {
        overflow-wrap: anywhere;
      }
      .origin-items {
        margin: 2px 0 0;
        padding-inline-start: 18px;
        overflow-wrap: anywhere;
      }
      span.origin-items {
        display: flex;
        flex-direction: column;
        padding-inline-start: 0;
      }
      .fold-toggle {
        display: inline-flex;
        align-items: center;
        gap: 2px;
        padding-inline-start: 0;
        text-align: start;
        --mdc-icon-size: 18px;
      }
      .split-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
      }
      .split-row {
        align-items: flex-start;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
      }
      .split-row input {
        flex: none;
        width: 18px;
        height: 18px;
        margin: 1px 0 0;
      }
      .origin-body {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        font-size: 0.875rem;
      }
      .timeline {
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .timeline li {
        position: relative;
        padding: 0 0 12px 22px;
      }
      .timeline li::before {
        content: "";
        position: absolute;
        inset-inline-start: 5px;
        top: 14px;
        bottom: 0;
        border-inline-start: 2px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .timeline li:last-child::before {
        display: none;
      }
      .timeline .dot {
        position: absolute;
        inset-inline-start: 0;
        top: 4px;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        background: var(--dot-color);
      }
      .timeline .entry-title {
        font-weight: 500;
      }
      .timeline .entry-meta {
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
      }
      .timeline li.note {
        padding-bottom: 8px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .timeline li.note .entry-title {
        font-weight: 400;
      }
      .timeline li.note .entry-meta {
        font-size: 0.75rem;
      }
      .timeline li.note .dot {
        top: 5px;
        inset-inline-start: 2px;
        width: 8px;
        height: 8px;
      }
      fieldset {
        margin: 0;
        padding: 0;
        border: none;
      }
      legend {
        margin-bottom: 8px;
        padding: 0;
      }
    `];_mergeAskedAt=0;_request=0;_checkRun=0;_loadedKey="";_rowsCache=null;constructor(){super(),this.snapshot=null,this.locale=de(void 0),this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._loadPrivate=!1,this._mode="view",this._copyState="idle",this._shareNumber=!0,this._shareCode=!1,this._shareState="idle",this._dateForm=bo,this._formError=null,this._numberForm="",this._numberError=null,this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._mergeAsk=!1,this._splitSelection=[],this._pendingPrivate=null,this._pendingReminder=null,this._checking=!1,this._checkStatus=null,this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null,this._originals=new Set}async open(e,r=null,n={}){this._parcelId=e,this._details=null,this._loadError=null,this._loadPrivate=!1,this._mode=n.mode==="number"&&this._parcel?.restricted!==!0?"number":"view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins(),this._load(),await this.showDialog(r),this.isOpen&&this._mode==="number"&&this.focusInDialog("[data-first]")}_switchTo(e){this._busy||e===this._parcelId||(this._parcelId=e,this._details=null,this._loadError=null,this._loadPrivate=!1,this._error=null,this._mode="view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkStatus=null,this._resetOrigins(),this._load(),this.focusAfterRender("[data-current-package]"))}_resetNumber(){this._numberForm="",this._numberError=null}_resetOrigins(){this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null,this._originals=new Set}dialogClosed(){this._request+=1,this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._loadPrivate=!1,this._mode="view",this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins()}canLightDismiss(){return this._mode==="view"&&!this._busy}willUpdate(e){if(super.willUpdate(e),!e.has("snapshot")||!this.isOpen||!this.snapshot)return;this._pendingPrivate=null,this._pendingReminder=null;let r=this.snapshot.parcels.find(n=>n.id===this._parcelId);r&&JSON.stringify(r)!==this._loadedKey&&this._load()}get _parcel(){let e=this._parcelId;return e===null?null:this.snapshot?this.snapshot.parcels.find(r=>r.id===e)??null:this._details?.parcel??null}async _load(){let e=this.hass,r=this._parcelId;if(!e||r===null)return;let n=++this._request,s=this.snapshot?.parcels.find(a=>a.id===r);if(this._loadedKey=s?JSON.stringify(s):"",s?.restricted){this._loading=!1,this._loadError=null,this._loadPrivate=!0;return}this._loading=!0,this._loadError=null,this._loadPrivate=!1;try{let a=await A(e,"get",{parcel_id:r});if(n!==this._request)return;let o=io(a);if(!o)throw new Error(i.unknownError);this._details=o}catch(a){n===this._request&&(this._loadError=H(a),this._loadPrivate=Ji(a))}finally{n===this._request&&(this._loading=!1)}}renderContent(){let e=this._parcel;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?x(e):i.details}
          </h2>
          ${e?this._renderBadges(e):d}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">${this._renderBody(e)}</div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:d}
      ${this._mode==="view"?this._renderStatus():d}
      ${e&&!e.restricted?this._renderActions(e):d}
    `}_renderStatus(){let e=this._originNotice,r=this._busy?"true":"false";return l`<div class="dialog-status" role="status">
      ${e?l`<div class="alert" data-origin-notice>
            <ha-icon icon="mdi:email-check-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.text}</span>
            ${e.show?l`<button
                  type="button"
                  class="btn"
                  aria-label=${i.showOtherParcelLabel}
                  aria-disabled=${r}
                  @click=${()=>this._showParcel(e.show)}
                >
                  ${i.showOtherParcel}
                </button>`:d}
            ${e.undo?l`<button type="button" class="btn" aria-disabled=${r} @click=${e.undo}>
                  ${i.undo}
                </button>`:d}
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissOriginNotice}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:d}
      ${this._checkStatus?l`<div class="alert">
            <ha-icon icon="mdi:email-sync-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${this._checkStatus}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissCheckStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:d}
    </div>`}_renderBadges(e){let r=e.ai?i.aiBadgeLabel:i.aiFilledLabel;return l`<div class="dialog-badges">
      <span class="badge" style=${ne({"--badge-color":at(xt(e))})}>
        ${J(e)}
      </span>
      ${(e.ai||e.ai_filled)&&!e.restricted?l`<span class="badge ai" title=${r}>
            ${i.aiBadge}<span class="sr-only">, ${r}</span>
          </span>`:d}
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${i.private}
          </span>`:d}
      ${e.provisional?l`<span class="badge info">${i.provisional}</span>`:d}
      ${this._returnsOf(e).length?l`<span class="badge return">
            <ha-icon icon=${dt} aria-hidden="true"></ha-icon>${i.returnBadge}
          </span>`:d}
      ${e.archived?l`<span class="badge">${i.archived}</span>`:d}
    </div>`}_returnsOf(e){return e.restricted?[]:aa(this.snapshot?.returns??[],e.id)}_renderBody(e){if(!e)return this._loadPrivate?l`<p class="empty" role="status">${i.parcelPrivate}</p>`:this.snapshot||!this._loading&&!this._loadError?l`<p class="empty">${i.notFound}</p>`:this._renderLoadState();switch(this._mode){case"date":return this._renderDateForm();case"number":return this._renderNumberForm();case"merge":return this._renderMerge(e);case"split":return this._renderSplit();case"archive":return l`<p>${i.archiveQuestion}</p>`;case"code":return this._renderCounter(e);case"share":return this._renderShare(e);case"help":return this._renderHelp(e);default:return this._renderView(e)}}_renderLoadState(){return this._loadPrivate?l`<p class="empty" role="status">${i.parcelPrivate}</p>`:this._loadError?l`<div class="alert error" role="alert">
        <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${u(i.detailsError,{message:this._loadError})}</span>
        <button type="button" class="btn" @click=${this._load}>${i.retry}</button>
      </div>`:l`<p class="empty" role="status">${i.loadingDetails}</p>`}_renderView(e){let r=e.restricted;return l`
      ${!r&&(e.ai||e.ai_filled)?l`<div class="alert">
            <ha-icon icon="mdi:robot-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.ai?i.aiNotice:i.aiFilledNotice}</span>
            <button
              type="button"
              class="btn"
              aria-label=${e.ai?i.confirmLabel:i.confirmFilledLabel}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._confirm}
            >
              ${i.confirm}
            </button>
          </div>`:d}
      ${!r&&e.auto_merged?this._renderMergeNotice(e):d}
      ${!r&&e.inferred?this._renderInferredNotice(e):d}
      ${!r&&e.delivered_by_hand?this._renderHandNotice(e):d}
      ${!r&&e.not_mine?this._renderNotMineNotice(e):d}
      ${!r&&e.awaiting_number?this._renderAwaitingNotice(e):d}
      ${!r&&e.attention.length?this._renderAttentionNotice(e):d}
      ${!r&&e.provisional?l`<p class="hint">${i.provisionalHint}</p>`:d}
      ${r?d:this._renderPossible(e)}
      ${r?d:this._renderRecipientQuestion(e)}
      ${this._renderFacts(e)}
      ${r?d:l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              .checked=${z(this._pendingPrivate??e.private)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._togglePrivate}
            />
            <span>${i.fieldPrivate}</span>
          </label>`}
      ${!r&&e.return_window?l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              data-return-reminder
              .checked=${z(this._pendingReminder??e.return_reminder)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._toggleReminder}
            />
            <span
              >${e.return_window.report?i.fieldReportReminder:i.fieldReturnReminder}</span
            >
          </label>`:d}
      ${r?d:this._renderOrigins()}
      <h3 class="section-title">${i.timeline}</h3>
      ${this._details?this._renderTimeline(this._details.timeline):this._renderLoadState()}
    `}get _rows(){let e=this._details;if(!e)return[];let r=this._rowsCache;if(r?.details===e&&r.locale===this.locale)return r.rows;let n=so(e.origins,this.locale);return this._rowsCache={details:e,locale:this.locale,rows:n},n}get _splitRows(){return this._rows.filter(e=>!e.edits)}get _splitChosen(){let e=new Set(this._splitRows.map(r=>r.lead));return this._splitSelection.filter(r=>e.has(r))}_renderOrigins(){let e=this._rows;if(!e.length)return d;let r=this._splitRows.length>=2;return l`<details class="origins" .open=${this._originsOpen} @toggle=${this._onOriginsToggle}>
      <summary class="section-title" data-origins-summary>${oo(e)}</summary>
      <p class="hint">${i.originsHint}</p>
      <ol class="origin-list">
        ${ao(e).map(n=>this._renderOriginEntry(n,r))}
      </ol>
    </details>`}_renderOriginEntry(e,r){if(e.type==="row")return l`<li class="origin" data-origin=${e.row.lead}>
        ${this._renderOriginBody(e.row,!1)}${this._renderRowActions(e.row,r)}
      </li>`;let n=this._openFolds.has(e.key),s=e.latest.said;return l`<li class="origin fold">
      <span class="origin-line">
        <button
          type="button"
          class="link-btn fold-toggle"
          aria-expanded=${n?"true":"false"}
          @click=${()=>this._toggleFold(e.key)}
        >
          <ha-icon icon=${n?"mdi:chevron-up":"mdi:chevron-down"} aria-hidden="true"></ha-icon>
          ${u(i.originRepeats,{count:String(e.rows.length),sender:e.header})}
        </button>
        ${s?l`<span class="muted">· ${u(i.originRepeatsLatest,{said:s})}</span>`:d}
      </span>
      ${n?l`<ol class="origin-list">
            ${e.rows.map(a=>l`<li class="origin" data-origin=${a.lead}>
                ${this._renderOriginBody(a,!1)}${this._renderRowActions(a,r)}
              </li>`)}
          </ol>`:d}
    </li>`}_renderOriginBody(e,r){let n=d;e.items.length&&r?n=l`<span class="origin-line origin-items">
        ${e.items.map(o=>l`<span class="origin-item">${o}</span>`)}
      </span>`:e.items.length&&(n=l`<ul class="origin-items" aria-label=${i.originItems}>
        ${e.items.map(o=>l`<li>${o}</li>`)}
      </ul>`);let s=e.ai==="all"?i.originAiAll:i.originAiPart,a=r?null:D(e.emailUrl);return l`<span class="origin-line">
        <strong>${e.header}</strong>${e.when?l`<span class="muted"> · ${e.when}</span>`:d}${e.ai?l`<span class="muted"> · ${s}</span>`:d}
      </span>
      ${e.said?l`<span class="origin-line">${e.said}</span>`:d}
      ${e.facts.length?l`<span class="origin-line muted">${e.facts.join(" \xB7 ")}</span>`:d}
      ${n}${a?l`<span class="origin-line"
            ><a
              class="link"
              href=${a}
              target="_blank"
              rel="noopener noreferrer"
              data-email-link
            >
              ${i.openEmail}<span class="sr-only"> ${i.opensInNewTab}</span>
              <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon></a
          ></span>`:d}`}_renderRowActions(e,r){let n=e.email&&this.snapshot?.settings.user_is_admin===!0;if(e.edits||!r&&!n)return d;let s=r?co(e.splitBlocked):null,a=this._busy?"true":"false",o=e.when?`${e.header} \xB7 ${e.when}`:e.header,c=d;return s?c=l`<span class="hint">${s}</span>`:r&&(c=l`<button
        type="button"
        class="btn"
        data-move
        aria-label=${u(i.moveToNewParcelLabel,{row:o})}
        aria-disabled=${a}
        @click=${()=>this._moveRow(e)}
      >
        ${i.moveToNewParcel}
      </button>`),l`<span class="row-actions">
      ${c}
      ${n?l`<button
            type="button"
            class="btn"
            data-test-email
            aria-label=${u(i.testEmailLabel,{row:o})}
            aria-haspopup="dialog"
            @click=${p=>this._testRow(e,p)}
          >
            ${i.testEmail}
          </button>`:d}
      ${n?l`<button
            type="button"
            class="btn"
            data-remove
            aria-label=${u(i.removeFromParcelsLabel,{row:o})}
            aria-disabled=${a}
            @click=${()=>this._removeRow(e)}
          >
            ${i.removeFromParcels}
          </button>`:d}
    </span>`}_renderPossible(e){let r=this.snapshot?.merge_suggestions,n=Vs(e,vn(r,e.id),this._dayContext());if(!n.length)return d;let s=this.locale,a=this._busy?"true":"false",o=x(e);return l`<section class="possible" aria-labelledby="possible-title">
      <h3 class="section-title" id="possible-title">${i.possibleMatches}</h3>
      ${Js(n).map((c,p)=>{let h=`possible-hint-${p}`;return l`<p class="hint" id=${h}>${c.hint}</p>
          <ul class="possible-list" aria-labelledby=${h}>
            ${c.matches.map(g=>{let m=Et(g.parcel,s);return l`<li class="possible-item" data-possible=${g.parcel.id}>
                ${this._renderCandidateLines(g.parcel,e.id)}
                ${pr(e,g.parcel)?l`<p class="hint" data-makes-private>${i.mergeMakesPrivate}</p>`:d}
                <span class="possible-actions">
                  <button
                    type="button"
                    class="btn"
                    data-accept
                    aria-label=${u(i.mergeSuggestedLabel,{candidate:m,title:o})}
                    aria-describedby=${h}
                    aria-disabled=${a}
                    @click=${()=>this._acceptPossible(g)}
                  >
                    ${i.mergeSuggested}
                  </button>
                  <button
                    type="button"
                    class="btn"
                    data-dismiss
                    aria-label=${u(i.notThisOneLabel,{candidate:m,title:o})}
                    aria-describedby=${h}
                    aria-disabled=${a}
                    @click=${()=>this._dismissPossible(g)}
                  >
                    ${i.notThisOne}
                  </button>
                </span>
              </li>`})}
          </ul>
          ${Zs(c.matches)?l`<div class="row-actions">
                <button
                  type="button"
                  class="btn"
                  data-box-done
                  aria-label=${u(i.boxDoneLabel,{title:o})}
                  aria-disabled=${a}
                  @click=${()=>this._boxDone(c.matches[0]?.suggestionId)}
                >
                  ${i.done}
                </button>
              </div>`:d}`})}
    </section>`}_boxDone(e){let r=this.hass;!r||e===void 0||this.runAction(()=>A(r,"suggestion/dismiss",{suggestion_id:e}),()=>{this.focusAfterRender("[data-autofocus]")})}_renderMergeNotice(e){let r=hn(e.auto_merged?.reason),n=this._mergeWaits(e)?"true":"false",s=x(e),a=this._details?.parcel.id===e.id&&this._details.merged_items_differ,o=r?u(a?i.mergedNoticeItems:i.mergedNotice,{reason:r}):a?i.mergedNoticeNoReasonItems:i.mergedNoticeNoReason;return l`<div class="alert warning">
      <ha-icon icon="mdi:call-merge" aria-hidden="true"></ha-icon>
      <span class="grow">${o}</span>
      <button
        type="button"
        class="btn"
        aria-label=${u(i.undoMergeLabel,{title:s})}
        aria-disabled=${n}
        @click=${this._undoMerge}
      >
        ${i.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${u(i.keepMergeLabel,{title:s})}
        aria-disabled=${n}
        @click=${this._keepMerge}
      >
        ${i.keep}
      </button>
    </div>`}_renderInferredNotice(e){let r=this._busy?"true":"false",n=x(e);return l`<div class="alert warning">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${Ps(e)}</span>
      <button
        type="button"
        class="btn"
        aria-label=${u(i.undoInferredLabel,{title:n})}
        aria-disabled=${r}
        @click=${this._undoDelivery}
      >
        ${i.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${u(i.keepInferredLabel,{title:n})}
        aria-disabled=${r}
        @click=${this._keepInferred}
      >
        ${i.keep}
      </button>
    </div>`}_renderHandNotice(e){return l`<div class="alert">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${i.handDeliveredNotice}</span>
      <button
        type="button"
        class="btn"
        data-undo-delivered
        aria-label=${u(i.undoHandDeliveredLabel,{title:x(e)})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._undoDelivery}
      >
        ${i.undo}
      </button>
    </div>`}_renderNotMineNotice(e){return l`<div class="alert" data-not-mine>
      <ha-icon icon="mdi:package-variant-remove" aria-hidden="true"></ha-icon>
      <span class="grow">${i.notMineNotice}</span>
      <button
        type="button"
        class="btn"
        data-unarchive
        aria-label=${u(i.undoNotMineLabel,{title:x(e)})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._unarchive}
      >
        ${i.undo}
      </button>
    </div>`}_renderAwaitingNotice(e){let r=x(e),n=D(e.order_link);return l`<div class="alert" data-awaiting-number>
      <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
      <div class="grow">
        <span>${n?i.awaitingNumberNotice:i.awaitingNumberNoLinkNotice}</span>
        <div class="alert-buttons">
          ${n?l`<a
                class="btn"
                href=${n}
                target="_blank"
                rel="noopener noreferrer"
                aria-label=${`${u(i.openOrderPageLabel,{title:r})} ${i.opensInNewTab}`}
              >
                ${i.openOrderPage}<ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
              </a>`:d}
          <button
            type="button"
            class="btn"
            data-mode="number"
            aria-label=${u(i.addTrackingNumberLabel,{title:r})}
            @click=${this._addNumber}
          >
            ${i.addTrackingNumber}
          </button>
        </div>
      </div>
    </div>`}_renderAttentionNotice(e){let r=this.locale;return l`<div class="alert warning" data-attention>
      <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
      <span class="grow">${e.attention.map(n=>pa(n,r)).join(" ")}</span>
    </div>`}_renderFacts(e){let r=this.locale,n=I(e),s=n||e.restricted?null:e.estimate,a=j(e.window_start,e.window_end,r),o=$(e),c=e.restricted?null:D(e.tracking_url),p=e.restricted?null:D(e.manage_url),h=e.restricted?null:D(e.live_url),g=e.tracking_number?.trim()??"",m=this._details?.orders??[],f=Ds(this.snapshot?.parcels??[],e),_=this._details?.parcel.id===e.id?this._details.parcel:null,k=e.has_code?_?.pickup_code??null:null,F=this._returnsOf(e),S=(je,tl)=>l`<div><dt>${je}</dt><dd>${tl}</dd></div>`,Pe=Ls(e,r),K=e.restricted?null:e.return_window,rt=this.snapshot?.settings.today??"",oi=Os(e,rt,r),Br=fn(e,r),li=Ts(e),di=Ss(e),ci=e.restricted?null:D(e.pickup_map_url),ui=e.restricted?null:D(e.pay_url),Nt=e.bring_id?l`<p class="hint" data-bring-id>${i.bringId}</p>`:d,pi=this._recipientFact(e);return l`<dl class="facts">
      ${S(i.status,Cs(e,r,rt))}
      ${pi?S(i.recipientLabel,pi):d}
      ${e.customs?S(i.customs,l`<span data-customs>${Hn(e.customs,r)}</span>${ui?l`<a class="link" href=${ui} target="_blank" rel="noopener noreferrer" data-pay>
                  ${i.payCustoms}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:e.customs.payment?l`<p class="hint" data-pay-through>${mo(e)}</p>`:d}`):d}
      ${Pe?S(i.delivered,Pe):d}
      ${K?S(K.report?i.reportBy:i.returnBy,this._returnWindowFact(K)):d}
      ${oi?S(i.nextAttempt,oi):d}
      ${n?S(i.expected,`${P(n.start,n.end,r,te)}${li?` \xB7 ${li}`:""}`):s?S(i.expected,l`${gr(s,r,te)}
                <p class="hint" data-estimate-reason>${ha(s,e)}</p>`):d}
      ${a?S(i.timeWindow,a):d}
      ${F.length?S(i.returnBadge,l`<ul>
              ${F.map(je=>this._renderReturnLink(je))}
            </ul>`):d}
      ${o||c||!e.restricted?S(i.carrier,l`${o??(e.restricted?"":i.notKnownYet)}${c?l`<a class="link" href=${c} target="_blank" rel="noopener noreferrer">
                  ${i.trackOnline}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:d}${p&&p!==c?l`<a
                  class="link"
                  href=${p}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-manage
                >
                  ${i.manageDelivery}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:d}${h&&h!==c&&h!==p?l`<a
                  class="link"
                  href=${h}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-live
                >
                  ${i.trackLive}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:d}`):d}
      ${g?l`<div>
            <dt><label for="tracking-number">${i.trackingNumber}</label></dt>
            <dd class="copy-row">
              <input id="tracking-number" readonly .value=${g} spellcheck="false" />
              <button
                type="button"
                class="btn"
                aria-label=${i.copyTrackingNumber}
                @click=${this._copy}
              >
                <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.copy}
              </button>
              <span class="copy-status hint" role="status">
                ${this._copyState==="copied"?i.copied:this._copyState==="failed"?i.copyFailed:""}
              </span>
            </dd>
          </div>`:d}
      ${f.length?S(i.packagesInShipment,l`<ul class="packages">
              ${f.map(je=>this._renderPackage(je,e.id))}
            </ul>`):d}
      ${e.merchant?S(i.merchant,e.merchant):d}
      ${e.seller?S(i.seller,e.seller):d}
      ${di?S(i.parcelAppName,di):d}
      ${this._renderOrders(e,m,S)}
      ${e.references.length?S(i.references,e.references.join(", ")):d}
      ${e.items.length?S(i.items,l`<ul>
              ${e.items.map(je=>l`<li>${je}</li>`)}
            </ul>`):d}
      ${e.pickup_point?S(i.pickupPoint,l`${e.pickup_point}${ci?l`<a class="link" href=${ci} target="_blank" rel="noopener noreferrer" data-map>
                  ${i.pickupMap}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:d}${Nt}`):d}
      ${Br?S(i.collectBy,e.collect_by_typical?l`${Br} · ${i.typical}
                  <p class="hint" data-typical>${i.collectTypicalHint}</p>
                  ${e.pickup_point?d:Nt}`:l`${Br}${e.pickup_point?d:Nt}`):e.collect_soon?S(i.collectBy,l`<span data-collect-soon>${i.collectSoon}</span>${e.pickup_point?d:Nt}`):d}
      ${k?S(i.pickupCode,l`${k}<button
                type="button"
                class="link-btn"
                data-show-code
                data-mode="code"
                @click=${this._showCode}
              >
                ${i.showCode}
              </button>`):d}
      ${e.restricted?d:S(i.parcelId,e.id)}
    </dl>`}_code(e){let r=this._details?.parcel.id===e.id?this._details.parcel:null;return e.has_code?r?.pickup_code??null:null}_renderCounter(e){let r=this._code(e),n=e.pickup_point?.split(",")[0]?.trim()||null,s=fn(e,this.locale);return l`<div class="counter">
      <p class="hint">${i.pickupCode}</p>
      <p class="counter-code" data-counter-code>
        <span aria-hidden="true">${r??""}</span><span class="sr-only">${ho(r??"")}</span>
      </p>
      ${n?l`<p>${n}</p>`:d}
      ${s?l`<p class="hint" data-counter-collect>
            ${i.collectBy}
            ${s}${e.collect_by_typical?` (${i.typical})`:""}
          </p>`:d}
      <p class="hint">${i.counterHint}${e.bring_id?` ${i.bringId}`:""}</p>
    </div>`}_shareStatus(){switch(this._shareState){case"shared":return i.shared;case"copied":return i.copied;case"failed":return i.shareFailed;default:return""}}_renderShare(e){let r=this._code(e),n=e.tracking_number?.trim(),s=fo(e,{number:this._shareNumber,code:this._shareCode?r:null},this.locale,this.snapshot?.settings.today??"");return l`<h3 class="section-title">${i.shareTitle}</h3>
      ${n?l`<label class="check-row">
            <input
              type="checkbox"
              data-share-number
              .checked=${z(this._shareNumber)}
              @change=${a=>{this._shareNumber=a.target.checked,this._shareState="idle"}}
            />
            <span>${i.shareNumber}</span>
          </label>`:d}
      ${r?l`<label class="check-row">
            <input
              type="checkbox"
              data-share-code
              .checked=${z(this._shareCode)}
              @change=${a=>{this._shareCode=a.target.checked,this._shareState="idle"}}
            />
            <span>${i.shareCode}</span>
          </label>`:d}
      <textarea
        id="share-text"
        class="share-text"
        readonly
        rows="6"
        aria-label=${i.shareTitle}
        .value=${s}
      ></textarea>
      <p class="hint">${i.shareHint}</p>
      <p class="copy-status hint" role="status">${this._shareStatus()}</p>`}_renderHelp(e){let r=e.order_links.filter(n=>n.order!==null);return l`<h3 class="section-title">${i.notReceivedTitle}</h3>
      <textarea
        id="help-text"
        class="share-text"
        readonly
        rows="9"
        aria-label=${i.notReceivedTitle}
        .value=${go(e,this.locale)}
      ></textarea>
      <p class="hint">${i.notReceivedHint}</p>
      ${r.length?l`<p>${r.map(n=>this._renderOrderLink(n,i.openOrder))}</p>`:d}
      <p class="copy-status hint" role="status">${this._shareStatus()}</p>`}_showCode(){this._setMode("code")}_startShare(){this._shareNumber=!0,this._shareCode=!1,this._shareState="idle",this._setMode("share")}_startHelp(){this._shareState="idle",this._setMode("help")}async _shareNow(){let e=this.renderRoot.querySelector("#share-text"),r=e?.value??"";if(this._shareState="idle",typeof navigator.share=="function")try{await navigator.share({text:r}),this._shareState="shared";return}catch(n){if(n instanceof DOMException&&n.name==="AbortError")return}this._shareState=await _o(r,e)?"copied":"failed"}async _copyHelp(){let e=this.renderRoot.querySelector("#help-text");this._shareState=await _o(e?.value??"",e)?"copied":"failed"}_renderOrders(e,r,n){let s=this.locale,a=e.restricted?[]:e.order_links;if(!r.length&&!a.length)return e.order_numbers.length?n(i.orders,e.order_numbers.join(", ")):d;let o=r.length?r.map(p=>({number:p.number,placed:p.placed_at})):e.order_numbers.map(p=>({number:p,placed:null})),c=a.filter(p=>p.order===null);return n(i.orders,l`<ul>
        ${o.map(p=>{let h=a.find(g=>g.order===p.number);return l`<li>
            ${p.number}${p.placed?` \xB7 ${N(p.placed,s)}`:""}
            ${h?this._renderOrderLink(h,i.openOrder):d}
          </li>`})}
        ${c.map(p=>l`<li>${this._renderOrderLink(p,i.openOrders)}</li>`)}
      </ul>`)}_renderOrderLink(e,r){let n=D(e.url);return n?l`<a class="link" href=${n} target="_blank" rel="noopener noreferrer" data-order-link>
          ${r}<span class="sr-only">${e.order?` ${e.order}`:""} ${i.opensInNewTab}</span>
          <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
        </a>`:d}_renderReturnLink(e){let r=this.snapshot?.settings.today??"",n=`${Tt(e,r)} \xB7 ${v(e.day,this.locale)}`;return e.restricted?l`<li>${n}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openReturn(e.id)}
      >
        ${n}
      </button>
    </li>`}_openReturn(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(ts,{detail:e})))}_renderPackage(e,r){let n=this.locale,s=e.tracking_number?.trim()||x(e),a=I(e),o=e.delivered_undated?e.delivered_timeless&&ie(e.delivered_at,n,we)||i.dateNotKnownInline:e.delivered_at?N(e.delivered_at,n):a?P(a.start,a.end,n):"",c=[J(e),o].filter(Boolean).join(" \xB7 ");return e.id===r?l`<li aria-current="true" tabindex="-1" data-current-package>
        <strong>${s}</strong>${c?` \xB7 ${c}`:""}
      </li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-label=${u(i.showPackage,{name:s})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._switchTo(e.id)}
      >
        ${s}</button
      >${c?` \xB7 ${c}`:""}
    </li>`}_renderTimeline(e){if(!e.length)return l`<p class="muted">${i.noTimeline}</p>`;let r=this.locale;return l`<ol class="timeline">
      ${Oc(e,r).map(n=>{if("count"in n)return this._renderNotes(n,r);let s=se(n.status),a=`${n.time}\0${n.label}`,o=n.translated?.trim()||null,c=o!==null&&this._originals.has(a),p=(o!==null&&!c?o:n.label).trim(),g=[n.undated?n.timeless&&ie(n.time,r,we)||i.dateNotKnown:N(n.time,r),Me(n.source)].filter(Boolean).join(" \xB7 ");return l`<li style=${ne({"--dot-color":at(n.status)})}>
          <span class="dot" aria-hidden="true"></span>
          <div class="entry-title">${s}</div>
          ${p&&p!==s?l`<div>${p}</div>`:d}
          ${o!==null?l`<div class="entry-meta" data-translated>
                ${c?i.timelineOriginal:i.timelineTranslated} ·
                <button type="button" class="link-btn" @click=${()=>this._toggleOriginal(a)}>
                  ${c?i.timelineShowTranslation:i.timelineShowOriginal}
                </button>
              </div>`:d}
          ${g?l`<div class="entry-meta">${g}</div>`:d}
        </li>`})}
    </ol>`}_toggleOriginal(e){let r=new Set(this._originals);r.delete(e)||r.add(e),this._originals=r}_renderNotes(e,r){let n=Es(e.home),s=e.count===1?n:u(e.count===2?i.homeTwice:i.homeTimes,{note:n,count:e.count}),o=[e.count===1?N(e.last,r):bs(e.first,e.last,r),Me("home")].filter(Boolean).join(" \xB7 ");return l`<li class="note" style=${ne({"--dot-color":at("home")})}>
      <span class="dot" aria-hidden="true"></span>
      <div class="entry-title">${s}</div>
      <div class="entry-meta">${o}</div>
    </li>`}_renderDateForm(){let e=this._dateForm,r=this._formError,n=(s,a,o,c=!1)=>{let p=r?.field===s;return l`<label class="field">
        <span class="field-label">${a}</span>
        <input
          type=${o}
          name=${s}
          .value=${z(e[s])}
          ?data-first=${c}
          aria-invalid=${p?"true":"false"}
          aria-describedby=${p?"date-error":d}
          @input=${this._onDateInput}
        />
      </label>`};return l`<form id="date-form" novalidate @submit=${this._saveDate}>
      <div class="form-grid">
        ${n("eta_start",i.fieldEtaStart,"date",!0)}
        ${n("eta_end",i.fieldEtaEnd,"date")}
        ${n("window_start",i.fieldWindowStart,"time")}
        ${n("window_end",i.fieldWindowEnd,"time")}
      </div>
      ${r?l`<div class="alert error" id="date-error" role="alert">
            <span class="grow">${r.message}</span>
          </div>`:d}
    </form>`}_renderNumberForm(){let e=this._numberError;return l`<form id="number-form" novalidate @submit=${this._saveNumber}>
      <label class="field">
        <span class="field-label">${i.fieldTrackingNumber}</span>
        <input
          name="tracking_number"
          required
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          data-first
          .value=${z(this._numberForm)}
          aria-invalid=${e?"true":"false"}
          aria-describedby=${e?"number-error number-hint":"number-hint"}
          @input=${this._onNumberInput}
        />
      </label>
      <p class="hint" id="number-hint">${i.addTrackingNumberHint}</p>
      ${e?l`<div class="alert error" id="number-error" role="alert">
            <span class="grow">${e}</span>
          </div>`:d}
    </form>`}_renderMerge(e){let{pool:r,shown:n,target:s}=this._mergeChoice(e),a=r.likely.length+r.older.length;if(!a)return l`<p class="empty">${i.noMergeCandidates}</p>`;let o=this._mergeQuery.trim()!=="",c=a>Cc,p=this._mergeOlder&&!o?r.likely.length:-1,h=!o&&!this._mergeOlder&&r.older.length>0,g=Rt(e,this.locale);return l`<p id="merge-intro">${i.mergeIntro}</p>
      ${g?l`<p class="hint" id="merge-evidence" data-amazon-tracking>${g}</p>`:d}
      ${c?l`<label class="field">
            <span class="field-label">${i.mergeSearch}</span>
            <input
              type="search"
              data-first
              autocomplete="off"
              placeholder=${i.mergeSearchPlaceholder}
              .value=${z(this._mergeQuery)}
              @input=${this._onMergeQuery}
            />
          </label>`:d}
      <fieldset class="merge-list" aria-describedby=${g?"merge-intro merge-evidence":"merge-intro"}>
        <legend class="sr-only">${i.mergeChoose}</legend>
        ${n.map((m,f)=>this._renderCandidate(m,e.id,{checked:m.id===s,first:!c&&f===0,olderFirst:f===p}))}
        ${o&&!n.length?l`<p class="empty">${i.mergeNoMatch}</p>`:d}
      </fieldset>
      ${h?l`<button
            type="button"
            class="link-btn"
            ?data-first=${!c&&!n.length}
            @click=${this._showOlderMerge}
          >
            ${u(i.mergeShowOlder,{count:String(r.older.length)})}
          </button>`:d}
      ${this._mergeHint&&!s?l`<p class="hint merge-hint" role="alert">${i.mergeChooseFirst}</p>`:d}
      ${this._mergeAsk&&s?this._renderMergeQuestion(e,s):d}`}_renderMergeQuestion(e,r){let n=this.snapshot?.parcels.find(o=>o.id===r);if(!n)return d;let{today:s}=this._dayContext(),a=u(i.mergeConflictQuestion,{first:_r(e,this.locale,s),second:_r(n,this.locale,s)});return l`<p class="hint merge-conflict" role="alert" data-merge-question>
      ${a} ${i.mergeConflictSplit}
    </p>`}_renderCandidate(e,r,n){return l`<label class="merge-option">
      <input
        type="radio"
        name="merge-target"
        value=${e.id}
        .checked=${z(n.checked)}
        ?data-first=${n.first}
        ?data-older-first=${n.olderFirst}
        @change=${this._onMergeTarget}
      />
      ${this._renderCandidateLines(e,r)}
    </label>`}_renderCandidateLines(e,r){let n=pt(e,this.locale),s=n.items?null:La(Ys(this.snapshot?.merge_suggestions,e.id,r)),a=Rt(e,this.locale),o=qs(e.id,this._ruledOut(r),this._pointsElsewhere(r)),c=this._anotherPackage(e,r);return l`<span class="merge-lines">
      <span class="merge-line"><strong>${n.title}</strong> · ${n.when}</span>
      ${c?l`<span class="merge-line ruled-out" data-another-package>
            <ha-icon icon="mdi:package-variant-closed-remove" aria-hidden="true"></ha-icon>
            <span>${c}</span>
          </span>`:d}
      ${o==="ruled_out"?l`<span class="merge-line ruled-out" data-ruled-out>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${i.amazonRulesOut}</span>
          </span>`:d}
      ${o==="elsewhere"?l`<span class="merge-line ruled-out" data-points-elsewhere>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${i.amazonPointsElsewhere}</span>
          </span>`:d}
      <span class="merge-line muted">${n.carrier}</span>
      ${a?l`<span class="merge-line muted" data-amazon-tracking>${a}</span>`:d}
      ${n.emails?l`<span class="merge-line muted">${n.emails}</span>`:d}
      <span class="merge-line items ${n.items?"":"muted"}">
        ${n.items??n.noItems}
      </span>
      ${s?l`<span class="merge-line items" data-also>${s}</span>`:d}
    </span>`}_anotherPackage(e,r){let n=this._parcel,{today:s,timeZone:a}=this._dayContext();return n?.id!==r||!hr(n,e,a)?null:u(i.mergeAnotherPackage,{package:_r(e,this.locale,s)})}_dayContext(){let e=this.snapshot?.settings;return{today:e?.today??"",timeZone:e?.time_zone??Intl.DateTimeFormat().resolvedOptions().timeZone}}_renderSplit(){return l`<fieldset aria-describedby="split-hint">
        <legend>${i.splitIntro}</legend>
        <div class="split-list">
          ${this._splitRows.map((e,r)=>l`<label class="check-row split-row">
              <input
                type="checkbox"
                .value=${e.lead}
                .checked=${z(this._splitSelection.includes(e.lead))}
                ?data-first=${r===0}
                @change=${this._onSplitChange}
              />
              <span class="origin-body">${this._renderOriginBody(e,!0)}</span>
            </label>`)}
        </div>
      </fieldset>
      <p class="hint" id="split-hint">${i.splitHint}</p>`}_renderActions(e){let r=this._busy?"true":"false",n=l`<button type="button" class="btn" data-cancel @click=${this._backToView}>
      ${i.cancel}
    </button>`;switch(this._mode){case"date":case"number":return l`<div class="dialog-actions">
          ${n}
          <button
            type="submit"
            form=${`${this._mode}-form`}
            class="btn primary"
            aria-disabled=${r}
          >
            ${i.save}
          </button>
        </div>`;case"merge":{let{pool:s,target:a}=this._mergeChoice(e);return l`<div class="dialog-actions">
          ${n}
          ${s.likely.length+s.older.length?l`<button
                type="button"
                class="btn primary"
                aria-disabled=${this._busy||!a?"true":"false"}
                @click=${this._merge}
              >
                ${this._mergeAsk&&a?i.mergeAnyway:i.mergeConfirm}
              </button>`:d}
        </div>`}case"split":{let s=sn(this._splitChosen,this._splitRows.length);return l`<div class="dialog-actions">
          ${n}
          <button
            type="button"
            class="btn primary"
            aria-disabled=${this._busy||!s?"true":"false"}
            @click=${this._split}
          >
            ${i.splitConfirm}
          </button>
        </div>`}case"archive":return l`<div class="dialog-actions">
          ${n}
          <button
            type="button"
            class="btn primary danger"
            aria-disabled=${r}
            @click=${this._archive}
          >
            ${i.archive}
          </button>
        </div>`;case"code":return l`<div class="dialog-actions">
          <button type="button" class="btn primary" data-cancel @click=${this._backToView}>
            ${i.done}
          </button>
        </div>`;case"share":case"help":{let s=this._mode==="share",a=s&&typeof navigator.share=="function";return l`<div class="dialog-actions">
          <button type="button" class="btn" data-cancel @click=${this._backToView}>
            ${i.done}
          </button>
          <button
            type="button"
            class="btn primary"
            data-first
            @click=${s?this._shareNow:this._copyHelp}
          >
            <ha-icon
              icon=${a?"mdi:share-variant":"mdi:content-copy"}
              aria-hidden="true"
            ></ha-icon
            >${a?i.share:i.copy}
          </button>
        </div>`}default:{let s=this._splitRows.length>=2;return l`<div class="dialog-actions" role="group" aria-label=${i.actions}>
          <button type="button" class="btn" data-mode="date" @click=${this._editDate}>
            ${i.editDate}
          </button>
          ${Za(e,this.snapshot?.settings.user_is_admin===!0)?l`<button
                type="button"
                class="btn"
                data-check-again
                title=${i.checkAgainHint}
                aria-disabled=${r}
                @click=${this._checkAgain}
              >
                ${this._checking?i.checkingAgain:i.checkAgain}
              </button>`:d}
          <button type="button" class="btn" data-mode="merge" @click=${this._startMerge}>
            ${i.mergeWith}
          </button>
          ${s?l`<button type="button" class="btn" data-mode="split" @click=${this._startSplit}>
                ${i.split}
              </button>`:d}
          ${po(e)?l`<button type="button" class="btn" data-mode="share" @click=${this._startShare}>
                ${i.share}
              </button>`:d}
          ${e.status==="delivered"&&!e.restricted?l`<button type="button" class="btn" data-mode="help" @click=${this._startHelp}>
                ${i.notReceived}
              </button>`:d}
          ${e.archived?d:l`<button
                type="button"
                class="btn danger"
                data-mode="archive"
                @click=${this._startArchive}
              >
                ${i.archive}
              </button>`}
          ${Qe(e.status)?l`<span class="spacer"></span>
                <button
                  type="button"
                  class="btn"
                  aria-disabled=${r}
                  @click=${this._markDelivered}
                >
                  <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${i.markDelivered}
                </button>`:d}
        </div>`}}}_setMode(e){this._mode=e,this._error=null,this._formError=null,this.focusAfterRender(e==="archive"?"[data-cancel]":"[data-first]","[data-cancel]")}_backToView(){let e=this._mode;this._mode="view",this._error=null,this._formError=null,this._resetNumber(),this.focusAfterRender(`[data-mode="${e}"]`)}_editDate(){let e=this._parcel;this._dateForm=e?ls(e):bo,this._setMode("date")}_addNumber(){this._resetNumber(),this._setMode("number")}_startMerge(){this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._mergeAsk=!1,this._setMode("merge")}_startSplit(){this._splitSelection=[],this._setMode("split")}_startArchive(){this._setMode("archive")}_parcelService(e,r,n,s){let a=this.hass,o=this._parcel;!a||!o||this.runAction(()=>ye(a,e,{parcel_id:o.id,...r}),n,s)}_confirm(){this._parcelService("update",{confirm:!0})}_mergeWaits(e){return this._busy||this._settledMerge!==null&&this._settledMerge===Un(e)}_undoMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let r=Un(e);this._originNotice=null,this._parcelService("undo_merge",{},()=>{this._settledMerge=r,this._originNotice={text:i.mergeUndoneNotice,undo:null,show:null}})}_keepMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let r=Un(e);this._parcelService("update",{confirm_merge:!0},()=>{this._settledMerge=r})}_unarchive(){this._parcelService("unarchive",{})}_undoDelivery(){this._parcelService("undo_delivery",{})}_keepInferred(){this._parcelService("update",{confirm_delivery:!0})}_markDelivered(){this._parcelService("mark_delivered",{})}async _checkAgain(){let e=this.hass,r=this._parcel;if(!e||!r||this._busy)return;let n=++this._checkRun,s=Dn(null);this._checkStatus=null,this._checking=!0,await this.runAction(async()=>{let a=await A(e,"parcel/check_again",{parcel_id:r.id});s=Dn(a)},()=>{let a=this.snapshot?.settings;this._checkStatus=Ja(s,{enabled:a?.ai_enabled===!0,mode:a?.ai_mode??"off"})}),n===this._checkRun&&(this._checking=!1)}_dismissCheckStatus(){this._checkStatus=null}_archive(){this._parcelService("archive",{},()=>this.closeDialog())}_onPrivateClick(e){this._busy&&e.preventDefault()}_returnWindowFact(e){let r=this.snapshot?.settings.today??"",n=r?Z(r,e.last_day):null,s=n===null?"":n<=0?i.returnLastDay:n===1?i.returnOneDayLeft:u(i.returnDaysLeft,{count:String(n)}),a=e.report?i.reportTypicalHint:i.returnTypicalHint;return l`${v(e.last_day,this.locale,te)}${s?` \xB7 ${s}`:""}${e.typical?l`<p class="hint" data-return-hint>${a}</p>`:d}`}_toggleReminder(e){let r=e.currentTarget.checked,n=this.hass,s=this._parcel;!n||!s||this._busy||(this._pendingReminder=r,this.runAction(async()=>{try{await ye(n,"update",{parcel_id:s.id,return_reminder:r})}catch(a){throw this._pendingReminder=null,a}}))}_togglePrivate(e){let r=e.currentTarget.checked,n=this.hass,s=this._parcel;!n||!s||this._busy||(this._pendingPrivate=r,this.runAction(async()=>{try{await ye(n,"update",{parcel_id:s.id,private:r})}catch(a){throw this._pendingPrivate=null,a}}))}_onDateInput(e){let r=e.currentTarget,n=r.name;this._dateForm={...this._dateForm,[n]:r.value},this._formError=null}_saveDate(e){e.preventDefault();let r=this._parcel;if(!r||this._busy)return;let n=this._dateForm,s=Zt(n);if(s){this._formError=s,this.focusAfterRender(`[name="${s.field}"]`);return}let a=ds(r.id,n);this._parcelService("update",a,()=>this._backToView())}_onNumberInput(e){let r=e.currentTarget;r.value!==this._numberForm&&(this._numberError=null),this._numberForm=r.value}_saveNumber(e){if(e.preventDefault(),!this._parcel||this._busy)return;let r=this._numberForm.trim(),n=os(r);if(this._numberError=n,n){this.focusAfterRender('[name="tracking_number"]');return}this._parcelService("update",{tracking_number:r},()=>this._numberSaved(),s=>{this._numberError=s,this.focusAfterRender('[name="tracking_number"]')})}_numberSaved(){this._mode="view",this._resetNumber(),this.focusAfterRender('[data-mode="date"]')}_mergePool(e){let r=this.snapshot;if(!r)return{likely:[],older:[]};let n=new Set([...this._ruledOut(e.id),...this._pointsElsewhere(e.id)]);return js(r.parcels,e,this._dayContext(),n)}_ruledOut(e){let r=this._details;return new Set(r?.parcel.id===e?r.contradicted:[])}_pointsElsewhere(e){let r=this._details;return new Set(r?.parcel.id===e?r.elsewhere:[])}_mergeChoice(e){let r=this._mergePool(e),n=this._mergeQuery.trim(),s=r.likely;n?s=Ks([...r.likely,...r.older],n):this._mergeOlder&&(s=[...r.likely,...r.older]);let a=s.some(o=>o.id===this._mergeTarget)?this._mergeTarget:"";return{pool:r,shown:s,target:a}}_onMergeTarget(e){this._mergeTarget=e.currentTarget.value,this._mergeHint=!1,this._mergeAsk=!1}_onMergeQuery(e){this._mergeQuery=e.currentTarget.value}_showOlderMerge(){this._mergeOlder=!0,this.focusAfterRender("[data-older-first]")}_acceptPossible(e){let r=this.hass;if(!r)return;let n=null;this.runAction(async()=>{let s=await A(r,"suggestion/accept",{suggestion_id:e.suggestionId,parcel_id:e.candidateId});n=typeof s?.parcel_id=="string"?s.parcel_id:null},()=>{n!==null&&n!==this._parcelId&&(this._parcelId=n,this._details=null,this._loadError=null,this._loadPrivate=!1,this._load()),this.focusAfterRender("[data-autofocus]")})}_dismissPossible(e){let r=this.hass;r&&this.runAction(()=>A(r,"suggestion/dismiss",{suggestion_id:e.suggestionId,parcel_id:e.candidateId}),()=>{this.focusAfterRender("[data-autofocus]")})}_merge(){let e=this.hass,r=this._parcel;if(!e||!r)return;let{target:n}=this._mergeChoice(r);if(!n){this._mergeHint=!0,this.focusAfterRender('input[name="merge-target"]');return}let s=this.snapshot?.parcels.find(o=>o.id===n),{timeZone:a}=this._dayContext();if(!this._mergeAsk&&s&&hr(r,s,a)){this._mergeAsk=!0,this._mergeAskedAt=Date.now(),this.focusAfterRender("[data-cancel]");return}this._mergeAsk&&Date.now()-this._mergeAskedAt<Pc||this.runAction(()=>ye(e,"merge",{parcel_ids:[r.id,n]}),()=>this._backToView())}_onSplitChange(e){let r=e.currentTarget,n=this._splitSelection.filter(s=>s!==r.value);this._splitSelection=r.checked?[...n,r.value]:n}_split(){let e=this._splitRows,r=this._splitChosen;sn(r,e.length)&&this._parcelService("split",{origins:lo(e,r)},()=>this._backToView())}_onOriginsToggle(e){this._originsOpen=e.currentTarget.open}_toggleFold(e){let r=new Set(this._openFolds);r.delete(e)||r.add(e),this._openFolds=r}_dismissOriginNotice(){this._originNotice=null}_showParcel(e){e!==null&&this._switchTo(e)}async _focusOrigins(){if(await this.updateComplete,!this.isOpen)return;let e=this.renderRoot.querySelector("dialog [data-origins-summary]");e?e.focus():this.focusInDialog("[data-autofocus]")}_moveRow(e){let r=this.hass,n=this._parcel;if(!r||!n||this._busy)return;let s=n.id,a=null;this._originNotice=null,this.runAction(async()=>{a=await Fi(r,"split",{parcel_id:s,origins:e.ids})},()=>{let o=a;this._originNotice={text:i.movedNotice,undo:o===null?null:()=>this._moveBack(s,o),show:o},this._load(),this._focusOrigins()})}_moveBack(e,r){let n=this.hass;!n||this._busy||this.runAction(()=>ye(n,"merge",{parcel_ids:[e,r]}),()=>{this._originNotice={text:i.movedBackNotice,undo:null,show:null},this._load(),this._focusOrigins()})}_renderRecipientQuestion(e){let r=e.recipient_question,n=r?pn(this.hass,r):null;if(!r||!n)return d;let s=this._busy?"true":"false";return l`<div
      class="alert"
      role="group"
      aria-labelledby="recipient-question"
      data-recipient-question
    >
      <ha-icon icon="mdi:account-question-outline" aria-hidden="true"></ha-icon>
      <span class="grow">
        <strong id="recipient-question">${u(i.recipientQuestion,{name:n})}</strong>
        <span class="hint recipient-hint">${u(i.recipientQuestionHint,{name:n})}</span>
      </span>
      <button
        type="button"
        class="btn"
        data-recipient-yes
        aria-label=${u(i.recipientYesLabel,{name:n})}
        aria-disabled=${s}
        @click=${()=>this._answerRecipient(r,"yes")}
      >
        ${i.recipientYes}
      </button>
      <button
        type="button"
        class="btn"
        data-recipient-no
        aria-label=${u(i.recipientNoLabel,{name:n})}
        aria-disabled=${s}
        @click=${()=>this._answerRecipient(r,"no")}
      >
        ${i.recipientNo}
      </button>
    </div>`}_recipientFact(e){let r=e.recipient,n=r&&!e.restricted?pn(this.hass,r):null;if(!r||!n)return null;let s=e.recipient_automatic?i.recipientAutomatic:i.recipientConfirmed;return l`<span data-recipient>${u(s,{name:n})}</span>${e.recipient_answerable?l` <button
            type="button"
            class="link-btn"
            data-recipient-not
            aria-disabled=${this._busy?"true":"false"}
            @click=${()=>this._answerRecipient(r,"no")}
          >
            ${u(i.recipientNotFor,{name:n})}
          </button>`:d}`}_answerRecipient(e,r){let n=this.hass,s=this._parcel;if(!n||!s||this._busy)return;let a=s.id;this.runAction(()=>A(n,"recipient",{parcel_id:a,person_id:e,answer:r}))}_testRow(e,r){let n=this._parcel;if(!n)return;let s={pick:{parcel_id:n.id,origin_id:e.lead},opener:r.currentTarget};this.dispatchEvent(new CustomEvent(rs,{detail:s}))}_removeRow(e){let r=this.hass,n=this._parcel;if(!r||!n||this._busy)return;let s=n.id,a=null,o=!0;this._originNotice=null,this.runAction(async()=>{let c=await A(r,"origin/remove",{parcel_id:s,origin_id:e.lead});a=typeof c?.filtered_id=="string"?c.filtered_id:null,o=typeof c?.parcel_id=="string"},()=>{let c=a;this._originNotice={text:o?i.removedNotice:i.removedGoneNotice,undo:c===null?null:()=>this._restoreRow(c,s),show:null},o&&this._load(),this._focusOrigins()})}_restoreRow(e,r){let n=this.hass;if(!n||this._busy)return;let s=null,a=[];this.runAction(async()=>{let o=await A(n,"review/restore",{filtered_id:e});s=typeof o?.review_id=="string"?o.review_id:null;let c=o?.parcel_ids;a=Array.isArray(c)?c.filter(p=>typeof p=="string"):[]},()=>{let o=this._parcelId===r&&!this.snapshot?.parcels.some(p=>p.id===r),c=uo({review:s,parcels:a},r,o);c.follow!==null&&(this._parcelId=c.follow,this._details=null,this._loadError=null,this._loadPrivate=!1),this._originNotice={text:Ac[c.notice],undo:null,show:c.show},this._load(),this._focusOrigins()})}async _copy(e){let r=e.currentTarget,n=this._parcel?.tracking_number?.trim();if(!n)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(n),this._copyState="copied";return}catch{}let s=this.renderRoot.querySelector("#tracking-number");s?.focus(),s?.select();let a=!1;try{a=document.execCommand("copy")}catch{a=!1}this._copyState=a?"copied":"failed",a&&r.focus()}};L("parcels-details-dialog",Bn);var zn=["all","active","recent","attention","completed"],$r={all:i.filterAll,active:i.filterActive,recent:i.filterRecent,attention:i.filterAttention,completed:i.filterCompleted},yo={recent:i.filterRecentHint,attention:i.filterAttentionHint},Sr="parcels-filter",Tr="parcels-filter-changed";function Wn(t){return typeof t=="string"&&zn.includes(t)}function vo(){try{return globalThis.localStorage??null}catch{return null}}function Rr(t=vo()){try{let e=t?.getItem(Sr);return Wn(e)?e:"all"}catch{return"all"}}function wo(t,e=vo(),r=globalThis.window??null){try{e?.setItem(Sr,t)}catch{}r?.dispatchEvent(new CustomEvent(Tr,{detail:t}))}function Nc(t,{today:e,timeZone:r}){let n=Te(e),s=ee(n,6),a=c=>c!==null&&y(c,n)>=0&&y(c,s)<=0;if(a(C(t.status_time,r))||a(C(t.delivered_at,r))||Re(t,{today:e,timeZone:r})?.kind==="late")return!0;let o=I(t);return o!==null&&y(o.start,s)<=0&&y(o.end,n)>=0}function ko(t,e,r){switch(e){case"active":return Qe(t.status)&&!t.not_mine;case"attention":return!t.not_mine&&fr(t,r);case"completed":return!Qe(t.status);case"recent":return Nc(t,r);default:return!0}}function xo(t,e,{today:r}){switch(e){case"active":return!Ie(t,r);case"completed":return Ie(t,r);case"attention":return!1;case"recent":{let n=Te(r);return y(t.day,n)>=0&&y(t.day,ee(n,6))<=0}default:return!0}}var jn=class extends W{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_returnId:{state:!0},_mode:{state:!0}};static styles=[O,G,T`
      .facts {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 12px 0 0;
      }
      .facts > div {
        display: grid;
        grid-template-columns: minmax(6rem, 32%) minmax(0, 1fr);
        gap: 12px;
        align-items: baseline;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .facts .hint {
        margin-top: 2px;
      }
      .link {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-inline-start: 8px;
        --mdc-icon-size: 16px;
      }
      .emails .entry-meta {
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
      }
    `];constructor(){super(),this.snapshot=null,this.locale=de(void 0),this._returnId=null,this._mode="view"}async open(e,r=null){this._returnId=e,this._mode="view",await this.showDialog(r)}dialogClosed(){this._returnId=null,this._mode="view"}canLightDismiss(){return this._mode==="view"&&!this._busy}get _return(){let e=this._returnId;return e===null?null:this.snapshot?.returns.find(r=>r.id===e)??null}renderContent(){let e=this._return,r=this.snapshot?.settings.today??"";return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?me(e):i.returnDetails}
          </h2>
          ${e?this._renderBadges(e,r):d}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">${this._renderBody(e)}</div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:d}
      ${e?this._renderActions(e,r):d}
    `}_renderBadges(e,r){return l`<div class="dialog-badges">
      <span class="badge return">
        <ha-icon icon=${dt} aria-hidden="true"></ha-icon>${Tt(e,r)}
      </span>
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${i.private}
          </span>`:d}
      ${e.archived?l`<span class="badge">${i.archived}</span>`:d}
    </div>`}_renderBody(e){return e?this._mode==="remove"?l`<p>${i.removeReturnQuestion}</p>`:l`<p class="hint">${i.returnHint}</p>
      ${this._renderFacts(e)}`:l`<p class="empty">${i.returnNotFound}</p>`}_renderFacts(e){let r=this.locale,n=(h,g)=>l`<div><dt>${h}</dt><dd>${g}</dd></div>`,s=wn(e.pickup_rule),a=e.restricted?null:$(e),o=e.restricted?null:D(e.tracking_url),c=e.tracking_number?.trim()??"",p=this._parcels(e);return l`<dl class="facts">
      ${e.pickup?n(i.pickup,l`${v(e.pickup,r)}${s?l`<div class="hint">${s}</div>`:d}`):d}
      ${e.picked_up?n(i.returnPickedUpAt,N(e.picked_up,r)):d}
      ${e.started?n(i.returnStartedDay,N(e.started,r)):d}
      ${a||o?n(i.returnCarrier,l`${a??""}${o?l`<a class="link" href=${o} target="_blank" rel="noopener noreferrer">
                  ${i.trackOnline}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:d}`):d}
      ${c?n(i.trackingNumber,c):d}
      ${e.order_numbers.length?n(i.orders,e.order_numbers.join(", ")):d}
      ${e.items.length?n(i.items,l`<ul>
              ${e.items.map(h=>l`<li>${h}</li>`)}
            </ul>`):d}
      ${p.length?n(i.returnSentBackFrom,l`<ul>
              ${p.map(h=>this._renderParcel(h))}
            </ul>`):d}
      ${e.emails.length?n(i.returnEmails,this._renderEmails(e)):d}
      ${e.restricted?d:n(i.returnId,e.id)}
    </dl>`}_parcels(e){let r=this.snapshot?.parcels??[];return e.parcel_ids.flatMap(n=>r.find(s=>s.id===n)??[])}_renderParcel(e){let r=x(e),n=e.delivered_undated?e.delivered_timeless&&ie(e.delivered_at,this.locale,we)||i.dateNotKnownInline:e.delivered_at?N(e.delivered_at,this.locale):"",s=[se(e.status),n].filter(Boolean).join(" \xB7 ");return e.restricted?l`<li>${r} · ${s}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-label=${u(i.showParcel,{name:r})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openParcel(e.id)}
      >
        ${r}</button
      > · ${s}
    </li>`}_renderEmails(e){let r=this.locale;return l`<ul class="emails">
      ${e.emails.map(n=>{let s=n.label.trim(),a=[n.time?N(n.time,r):"",Me(n.source)].filter(Boolean).join(" \xB7 ");return l`<li>
          ${s?l`<div>${s}</div>`:d}
          <div class="entry-meta">${a}</div>
        </li>`})}
    </ul>`}_renderActions(e,r){let n=this._busy?"true":"false",s=!e.restricted&&this.snapshot?.settings.user_is_admin===!0;if(this._mode==="remove"&&s)return l`<div class="dialog-actions">
        <button type="button" class="btn" data-cancel @click=${this._backToView}>
          ${i.cancel}
        </button>
        <button
          type="button"
          class="btn primary danger"
          aria-disabled=${n}
          @click=${this._remove}
        >
          ${i.removeReturn}
        </button>
      </div>`;let a=ta(e,r),o=ra(e,r);return!s&&!a&&!o?d:l`<div class="dialog-actions" role="group" aria-label=${i.actions}>
      ${s?l`<button type="button" class="btn danger" data-mode="remove" @click=${this._startRemove}>
            ${i.removeReturn}
          </button>`:d}
      <span class="spacer"></span>
      ${o?l`<button
            type="button"
            class="btn"
            aria-label=${u(i.undoPickedUpLabel,{title:me(e)})}
            aria-disabled=${n}
            @click=${()=>this._markPickedUp(!1)}
          >
            ${i.undo}
          </button>`:d}
      ${a?l`<button
            type="button"
            class="btn primary"
            aria-disabled=${n}
            @click=${()=>this._markPickedUp(!0)}
          >
            <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${i.markPickedUp}
          </button>`:d}
    </div>`}_markPickedUp(e){let r=this.hass,n=this._return;if(!r||!n)return;let s=e?"mark_return_picked_up":"undo_return_picked_up";this.runAction(()=>ye(r,s,{return_id:n.id}))}_startRemove(){this._mode="remove",this._error=null,this.focusAfterRender("[data-cancel]")}_backToView(){this._mode="view",this._error=null,this.focusAfterRender('[data-mode="remove"]')}_remove(){let e=this.hass,r=this._return;!e||!r||this.runAction(()=>A(e,"return/remove",{return_id:r.id}),()=>this.closeDialog())}_openParcel(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(es,{detail:e})))}};L("parcels-return-dialog",jn);function Er(t,e,r){let n=t.get(e);return n==="pending"||n!==void 0&&n===r}function Pr(t,e,r){if(!e.size)return t;let n=t.filter(s=>!Er(e,s.id,r));return n.length===t.length?t:n}function qn(t,e){let r=new Map(t);for(let n of e)r.set(n,"pending");return r}function Kn(t,e){let r=new Map(t);for(let n of e)r.delete(n);return r}function Gn(t,e,r,n){let s=new Map(t);for(let a of e)r&&n(a)?s.set(a,r):s.delete(a);return s}function So(t,e){let r=null;for(let[n,s]of t)s!=="pending"&&s!==e&&(r??=new Map(t),r.delete(n));return r??t}function To(t,e,r){return t.find(n=>n.dataset.itemId===e.id)??(r===null?void 0:t.find(n=>n.dataset.boxMore===r))??t[Math.min(Math.max(e.index,0),t.length-1)]}function Ro(t,e){if(t<=0)return null;let r=t===1?i.aiQueueOne:u(i.aiQueueMany,{count:t});if(e===null)return r;let n=Math.max(1,Math.round(e/60));return n<120?u(i.aiQueueMinutes,{queue:r,minutes:n}):u(i.aiQueueHours,{queue:r,hours:Math.round(n/60)})}function mt(t,e,r){return t<=0?null:t===1?e:u(r,{count:t})}function Eo(t){let e=[mt(t.added,i.trustAddedOne,i.trustAddedMany),mt(t.rechecking,i.trustRecheckOne,i.trustRecheckMany),mt(t.kept,i.trustKeptOne,i.trustKeptMany)].filter(r=>r!==null);return e.length?u(i.trustDoneWith,{domain:t.domain,parts:e.join(", ")}):u(i.trustDone,{domain:t.domain})}var $o=3;function Mc(t){return t.length<2?t[0]??"":u(i.listAnd,{list:t.slice(0,-1).join(", "),last:t.at(-1)??""})}function Po(t){if(t.count<=0)return null;let e=t.count===1?i.unreadOne:u(i.unreadMany,{count:t.count});if(!t.senders.length)return`${e}.`;let r=t.senders.slice(0,$o),n=t.unnamed===1?i.unreadUnknownOne:i.unreadUnknownMany,s=t.senders.length>$o?[...r,i.unreadOthers]:t.unnamed>0?[...r,n]:r;return u(i.unreadFrom,{unread:e,senders:Mc(s)})}function Ao(t){let e=[mt(t.read,i.retryReadOne,i.retryReadMany),mt(t.failed,i.retryFailedOne,i.retryFailedMany),mt(t.gone,i.retryGoneOne,i.retryGoneMany)].filter(r=>r!==null);return e.length?u(i.retryDoneWith,{parts:e.join(", ")}):i.retryNothing}function Co(t){let e=[[i.checkHeaders,String(t.headers)]];return t.servers.length&&e.push([i.checkServers,t.servers.map(r=>r||i.checkNoServer).join(", ")]),t.originals>0&&e.push([i.checkOriginals,String(t.originals)]),t.used===null?(e.push([i.checkUsed,i.checkUsedNone]),e):(e.push([i.checkUsed,u(i.checkUsedHeader,{n:t.used+1})],["DKIM",t.dkim||i.checkNoResult],["DMARC",t.dmarc||i.checkNoResult],["SPF",t.spf||i.checkNoResult]),e)}function Lo(t){let e=t.subject.trim();return e||(t.removed?i.removedFromParcel:i.noSubject)}var Ar="parcels-show-review";function Oo(t=globalThis.window??null){if(!t)return!1;let e=new CustomEvent(Ar,{cancelable:!0});return t.dispatchEvent(e),e.defaultPrevented}var Cr="parcels-review-done";function No(t,e=globalThis.window??null){if(!e)return!1;let r=t.parcels.length?[t,{...t,parcels:[]}]:[t];for(let n of r){let s=new CustomEvent(Cr,{detail:n,cancelable:!0});if(e.dispatchEvent(s),s.defaultPrevented)return!0}return!1}function Mo(t){return t.review.length+t.merge_suggestions.length+(t.unread_emails.count>0?1:0)}var Ic="parcels/subscribe",Io=[2e3,1e4,3e4,6e4,3e5],Lr=new Map,Dc=0;function Fo(t,e){try{t(e)}catch(r){console.error(r)}}function Do(t,e){t.state=e;for(let r of[...t.listeners.values()])Fo(r,e)}function Ho(t){try{t().catch(()=>{})}catch{}}function Nr(t){t.retryTimer!==void 0&&(clearTimeout(t.retryTimer),t.retryTimer=void 0)}function Or(t){t.connection.removeEventListener("ready",t.onReady),t.connection.removeEventListener("disconnected",t.onDisconnected)}function Fc(t){Nr(t);let e=Io[Math.min(t.retries,Io.length-1)]??3e5;t.retries+=1,t.retryTimer=setTimeout(()=>{t.retryTimer=void 0,Vn(t)},e)}function Vn(t){if(t.released||t.unsubscribe||t.pending||t.listeners.size===0)return;Nr(t);let e=++t.attempt,r=t.epoch,n=()=>!t.released&&t.attempt===e;t.pending=!0;let s;try{s=t.connection.subscribeMessage(a=>{n()&&(t.retries=0,Do(t,{snapshot:no(a),error:null}))},{type:Ic},{resubscribe:!1})}catch(a){s=Promise.reject(a)}s.then(a=>{if(n()){t.pending=!1,t.unsubscribe=a;return}t.epoch===r&&Ho(a),t.released&&t.attempt===e+1&&(t.pending=!1,Or(t))},a=>{n()?(t.pending=!1,Do(t,{snapshot:t.state.snapshot,error:H(a)}),Fc(t)):t.released&&t.attempt===e+1&&(t.pending=!1,Or(t))})}function Hc(t,e){if(!t.listeners.delete(e)||t.listeners.size>0)return;t.released=!0,t.attempt+=1,Nr(t),Lr.get(t.connection)===t&&Lr.delete(t.connection);let r=t.unsubscribe;t.unsubscribe=null,r&&Ho(r),t.pending||Or(t)}function Uc(t){let e={connection:t,listeners:new Map,state:{snapshot:null,error:null},epoch:0,attempt:0,unsubscribe:null,pending:!1,released:!1,retries:0,retryTimer:void 0,onReady:()=>{e.released||e.unsubscribe||(e.pending=!1,e.retries=0,Vn(e))},onDisconnected:()=>{e.epoch+=1,e.attempt+=1,e.unsubscribe=null,e.pending=!1,Nr(e),e.released&&Or(e)}};return e}function Uo(t,e){let r=++Dc,n=Lr.get(t);n?(n.listeners.set(r,e),(n.state.snapshot||n.state.error)&&Fo(e,n.state)):(n=Uc(t),Lr.set(t,n),n.listeners.set(r,e),t.addEventListener("ready",n.onReady),t.addEventListener("disconnected",n.onDisconnected),Vn(n));let s=n,a=!0;return()=>{a&&(a=!1,Hc(s,r))}}var Mr=class{snapshot=null;error=null;_host;_connection=null;_unsubscribe=null;_hostConnected=!1;constructor(e){this._host=e,e.addController(this)}setConnection(e){e!==this._connection&&(this._release(),this._connection=e,this.snapshot=null,this.error=null,this._hostConnected&&this._subscribe(),this._host.requestUpdate())}hostConnected(){this._hostConnected=!0,this._subscribe()}hostDisconnected(){this._hostConnected=!1,this._release()}_subscribe(){!this._connection||this._unsubscribe||(this._unsubscribe=Uo(this._connection,e=>{this.snapshot=e.snapshot??this.snapshot,this.error=e.error,this._host.requestUpdate()}))}_release(){let e=this._unsubscribe;this._unsubscribe=null,e?.()}};var Bc=1024*1024,zc=/^parcels-sample-\d{4}-\d{2}-\d{2}\.eml$/,Wc={dmarc:"DMARC",dkim:"DKIM"},Bo={not_configured:i.testAiNotConfigured,AITimeout:i.testAiTimeout,AIUnavailable:i.testAiUnavailable,AIRefused:i.testAiRefused,AIBadOutput:i.testAiBadOutput};function Ue(t){return typeof t=="object"&&t!==null&&!Array.isArray(t)?t:null}function M(t){return typeof t=="string"&&t.trim()?t:null}function Ir(t){return Array.isArray(t)?t.filter(e=>typeof e=="string"&&e.trim()!==""):[]}function jo(t){return typeof t=="number"&&Number.isFinite(t)?t:null}function ft(t){return Array.isArray(t)?t.map(Ue).filter(e=>e!==null):[]}function Qn(t,e){return Object.hasOwn(t,e)?t[e]??e:Ze(e)}function jc(t){return{carrier:M(t.carrier),trackingNumber:M(t.tracking_number),kind:M(t.kind),etaStart:M(t.eta_start),etaEnd:M(t.eta_end),windowStart:M(t.window_start),windowEnd:M(t.window_end),pickupPoint:M(t.pickup_point),hasCode:t.has_code===!0,collectBy:M(t.collect_by),nextAttempt:M(t.next_attempt)}}function qo(t){let e=Ue(t);return!e||typeof e.kind!="string"?null:{reader:typeof e.reader=="string"?e.reader:"",kind:e.kind,confidence:jo(e.confidence),merchant:M(e.merchant),orderNumbers:Ir(e.order_numbers),items:Ir(e.items),recipient:M(e.recipient),shipments:ft(e.shipments).map(jc)}}function qc(t){let e=Ue(t)??{};return{action:typeof e.action=="string"?e.action:"",reason:M(e.reason),shipments:ft(e.shipments).map(r=>({trackingNumber:M(r.tracking_number),parcels:ft(r.parcels).flatMap(n=>typeof n.id=="string"?[{id:n.id,title:M(n.title)}]:[])}))}}function Kc(t){let e=Ue(t);return e?{error:M(e.error),seconds:jo(e.seconds),reading:qo(e.reading),notes:Ir(e.notes)}:null}function Gc(t){let e=t?.reading;if(!e)return[];let r=[...e.orderNumbers,...e.shipments.flatMap(n=>n.trackingNumber?[n.trackingNumber]:[])];return[...new Set(r.filter(n=>n.length<=64))].slice(0,50)}function zo(t){let e=Ue(t),r=qo(e?.reading);if(!e||!r)return null;let n=Ue(e.why)??{},s=Ue(n.sender)??{};return{source:e.source==="file"?"file":"mailbox",checkedAs:e.checked_as==="google"||e.checked_as==="microsoft"?e.checked_as:null,subject:typeof e.subject=="string"?e.subject:"",sender:typeof e.sender=="string"?e.sender:"",received:M(e.received),text:typeof e.text=="string"?e.text:null,reading:r,why:{sender:{domain:typeof s.domain=="string"?s.domain:"",authenticated:s.authenticated===!0,known:s.known===!0,verified:s.verified===!0,shopify:s.shopify===!0,method:typeof s.method=="string"?s.method:"none",reason:M(s.reason)},notes:Ir(n.notes)},would:qc(e.would),ai:Kc(e.ai)}}function Vc(t){let e=Ue(t);if(!e||typeof e.ok!="boolean")return null;let r=M(e.eml),n=e.ok&&r!==null,s=typeof e.filename=="string"&&zc.test(e.filename)?e.filename:"parcels-sample.eml";return{ok:n,reason:n?null:M(e.reason),file:n&&r!==null?{filename:s,mime:"message/rfc822",content:r}:null,originalText:typeof e.original_text=="string"?e.original_text:"",sampleText:typeof e.sample_text=="string"?e.sample_text:"",replaced:ft(e.replaced).flatMap(a=>typeof a.kind=="string"&&typeof a.count=="number"?[{kind:a.kind,count:a.count,formats:ft(a.formats).flatMap(o=>typeof o.before=="string"&&typeof o.after=="string"?[{before:o.before,after:o.after}]:[])}]:[]),parts:ft(e.parts).slice(0,40).flatMap(a=>typeof a.type=="string"?[{type:a.type,bytes:typeof a.bytes=="number"?a.bytes:null,encoding:M(a.encoding),charset:M(a.charset),file:a.file===!0}]:[])}}function Yc(t){return[t.bytes===null?t.type:t.bytes===1?u(i.testSamplePartByte,{type:t.type}):u(i.testSamplePartBytes,{type:t.type,bytes:t.bytes}),t.encoding,t.charset,t.file?i.testSamplePartFile:null].filter(r=>!!r).join(", ")}function Qc(t){return!t||t==="none"?i.testReaderNone:t==="ai"?i.testReaderAi:$({carrier:t,carrier_name:null})??Ze(t)}function Zc(t){let e=t.domain||i.testNone,r=Qn(Wc,t.method),n;return t.verified?n=u(i.testSenderVerified,{domain:e,method:r}):t.authenticated?n=u(i.testSenderUnknown,{domain:e,method:r}):n=u(i.testSenderUnverified,{domain:e,reason:St(t.reason??"not_aligned")}),t.shopify?[n,i.testSenderShopify]:[n]}function Wo(t){return sr(t)??ar(t)??Ze(t)}function Jc(t){let e=r=>St(t.reason??r);switch(t.action){case"apply":{if(!t.shipments.length)return[i.testWouldNothing];let r=t.shipments.length>1;return t.shipments.map(n=>{let s=n.parcels.map(o=>o.title??i.testWouldHidden),a=i.testWouldOwn;return s.length===1?a=u(i.testWouldJoin,{parcels:s[0]??""}):s.length>1&&(a=u(i.testWouldJoinMany,{parcels:s.join(", ")})),r&&n.trackingNumber?`${n.trackingNumber}: ${a}`:a})}case"review":return[u(i.testWouldReview,{reason:e("low_confidence")})];case"ai":return[u(i.testWouldAi,{reason:e("low_confidence")})];case"filtered":return[i.testWouldFiltered];case"ignore":return[t.reason==="ignored_sender"?i.testWouldIgnored:i.testWouldUnverified];case"not_parcel":return[i.testWouldNotParcel];case"refund":return[i.testWouldRefund];case"return":return[i.testWouldReturn];default:return[u(i.testWouldUnknown,{action:t.action||"?"})]}}function Xc(t){return Object.hasOwn(Bo,t)?Bo[t]??t:i.testAiFailed}function eu(t,e){if(Math.round(t*10)===10)return i.testAiTimeOne;let r;try{r=new Intl.NumberFormat(e.language,{maximumFractionDigits:t<10?1:0}).format(t)}catch{r=String(Math.round(t))}return u(i.testAiTime,{seconds:r})}function tu(t){let e=u(i.testSampleCount,{kind:Qn(Vi,t.kind),count:t.count}),r=[...new Set(t.formats.map(n=>u(i.testSampleFormats,n)))];return r.length?`${e} (${r.join(", ")})`:e}function ru(t,e="mailbox"){let r=e==="file"&&t&&Object.hasOwn(tn,t)?tn:Qi,n=t&&Object.hasOwn(r,t)?r[t]:null;return n?`${i.testSampleRefused} ${n}`:i.testSampleRefused}async function nu(t){let e=new Uint8Array(await t.arrayBuffer()),r="";for(let n=0;n<e.length;n+=32768)r+=String.fromCharCode(...e.subarray(n,n+32768));return btoa(r)}function Q(t,e){return e?l`<dt>${t}</dt><dd>${e}</dd>`:d}var Yn=class extends W{static properties={locale:{attribute:!1},_test:{state:!0},_fileName:{state:!0},_ai:{state:!0},_aiBusy:{state:!0},_aiError:{state:!0},_sample:{state:!0},_sampleBusy:{state:!0},_sampleError:{state:!0},_shareable:{state:!0},_outcome:{state:!0}};static styles=[O,G,T`
      @media (min-width: 601px) and (min-height: 501px) {
        dialog {
          width: min(
            960px,
            calc(100vw - 32px - var(--parcels-inset-left) - var(--parcels-inset-right))
          );
        }
      }
      .dialog-content > p {
        margin: 0 0 12px;
      }
      section {
        margin-top: 16px;
      }
      .facts {
        display: grid;
        grid-template-columns: minmax(7rem, max-content) minmax(0, 1fr);
        gap: 4px 12px;
        margin: 0 0 8px;
        font-size: 0.875rem;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul,
      .lines {
        margin: 0;
        padding-inline-start: 18px;
      }
      .lines {
        font-size: 0.875rem;
        overflow-wrap: anywhere;
      }
      .sub-title {
        margin: 12px 0 4px;
        font-size: 0.8125rem;
        font-weight: 600;
        color: var(--secondary-text-color, #727272);
      }
      .status {
        margin: 8px 0 0;
      }
      .status:empty {
        margin: 0;
      }
      .alert {
        margin: 12px 0 0;
      }
      .compare {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }
      .compare section {
        margin-top: 4px;
      }
      @media (max-width: 700px) {
        .compare {
          grid-template-columns: minmax(0, 1fr);
        }
      }
      .mail-text {
        max-height: 40vh;
        overflow: auto;
        padding: 8px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 8px;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        font-family: var(--code-font-family, ui-monospace, monospace);
        font-size: 0.8125rem;
        line-height: 1.4;
      }
      .row-actions {
        margin-top: 8px;
      }
      .read-text {
        margin-top: 8px;
      }
      .read-text summary {
        cursor: pointer;
      }
    `];_pick=null;_request=0;constructor(){super(),this.locale=de(void 0),this._test=null,this._fileName=null,this._ai=null,this._aiBusy=!1,this._aiError=null,this._sample=null,this._sampleBusy=!1,this._sampleError=null,this._shareable=null,this._outcome="idle"}async open(e,r=null){this._reset(),this._pick=e,await this.showDialog(r),await this._load()}async openFile(e,r=null){if(this._reset(),this._fileName=e.name||null,await this.showDialog(r),e.size>Bc){this._error=i.testFileTooLarge;return}let n=this._request,s;try{s=await nu(e)}catch{n===this._request&&this.isOpen&&(this._error=i.testFileUnreadable);return}n!==this._request||!this.isOpen||(this._pick={eml:s},await this._load())}dialogClosed(){this._reset()}_reset(){this._request+=1,this._pick=null,this._test=null,this._fileName=null,this._ai=null,this._aiBusy=!1,this._aiError=null,this._sample=null,this._sampleBusy=!1,this._sampleError=null,this._shareable=null,this._outcome="idle"}async _load(){let e=this.hass,r=this._pick;if(!e||!r||!this.isOpen)return;let n=this._request;try{let s=await A(e,"test_email",{...r});if(n!==this._request||!this.isOpen)return;this._test=zo(s),this._test===null&&(this._error=i.testEmailFailed)}catch(s){n===this._request&&this.isOpen&&(this._error=u(i.actionFailed,{message:H(s)}))}}async _readWithAi(){let e=this.hass,r=this._pick;if(!e||!r||this._aiBusy)return;let n=this._request;this._aiBusy=!0,this._aiError=null,this._ai=null;try{let s=await A(e,"test_email",{...r,use_ai:!0});if(n!==this._request||!this.isOpen)return;this._ai=zo(s)?.ai??null,this._ai===null&&(this._aiError=i.testAiFailed)}catch(s){n===this._request&&this.isOpen&&(this._aiError=u(i.actionFailed,{message:H(s)}))}finally{n===this._request&&(this._aiBusy=!1)}}async _makeSample(){let e=this.hass,r=this._pick;if(!e||!r||this._sampleBusy)return;let n=this._request;this._sampleBusy=!0,this._sampleError=null,this._sample=null,this._shareable=null,this._outcome="idle";try{let s=await A(e,"test_email/sample",{...r,numbers:Gc(this._ai)});if(n!==this._request||!this.isOpen)return;let a=Vc(s);this._sample=a,this._shareable=a?.file?er(a.file):null,a===null&&(this._sampleError=i.testSampleRefused)}catch(s){n===this._request&&this.isOpen&&(this._sampleError=u(i.actionFailed,{message:H(s)}))}finally{n===this._request&&(this._sampleBusy=!1)}}_download(){let e=this._sample?.file;e&&(Xt(e),this._outcome="downloaded")}async _share(){let e=this._sample?.file,r=this._shareable;if(!(!e||!r)){this._outcome="idle";try{await navigator.share({files:[r],title:e.filename}),this._outcome="shared"}catch(n){n instanceof DOMException&&n.name==="AbortError"||(this._outcome="share-failed")}}}renderContent(){let e=this._test,r=d;return e?r=this._renderTest(e):this._error||(r=l`<p class="hint" role="status">${i.testEmailLoading}</p>`),l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.testEmailTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p class="hint">${i.testEmailIntro}</p>
        ${r}
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:d}
      <div class="dialog-actions">
        <span class="spacer"></span>
        <button type="button" class="btn" data-autofocus @click=${this.closeDialog}>
          ${i.close}
        </button>
      </div>
    `}_renderTest(e){let r=e.why.notes;return l`<dl class="facts" data-email>
        <dt>${i.testSubject}</dt>
        <dd>${e.subject||i.testNone}</dd>
        <dt>${i.testFrom}</dt>
        <dd>${e.sender||i.testNone}</dd>
        ${Q(i.testReceived,e.received?N(e.received,this.locale):null)}
      </dl>
      <p class="hint" data-source>${this._sourceText(e)}</p>
      <section aria-labelledby="test-reading-title">
        <h3 class="section-title" id="test-reading-title">${i.testReadingTitle}</h3>
        ${this._renderReading(e.reading,"parcels")}
        ${e.text===null?d:l`<details class="read-text" data-read-text>
              <summary>${i.testReadText}</summary>
              <p class="hint">${i.testReadTextHint}</p>
              ${e.text?l`<div
                    class="mail-text"
                    role="region"
                    tabindex="0"
                    aria-label=${i.testReadText}
                    data-text
                  >${e.text}</div>`:l`<p class="hint" data-text-empty>${i.testReadTextEmpty}</p>`}
            </details>`}
      </section>
      <section aria-labelledby="test-why-title">
        <h3 class="section-title" id="test-why-title">${i.testWhyTitle}</h3>
        <ul class="lines" data-why>
          ${Zc(e.why.sender).map(n=>l`<li>${n}</li>`)}
        </ul>
        ${r.length?l`<p class="sub-title" id="test-notes-title">${i.testNotes}</p>
              <ul class="lines" aria-labelledby="test-notes-title" data-notes>
                ${r.map(n=>l`<li>${Wo(n)}</li>`)}
              </ul>`:d}
      </section>
      <section aria-labelledby="test-would-title">
        <h3 class="section-title" id="test-would-title">${i.testWouldTitle}</h3>
        <ul class="lines" data-would>
          ${Jc(e.would).map(n=>l`<li>${n}</li>`)}
        </ul>
      </section>
      ${this._renderAi()} ${this._renderSample()}`}_sourceText(e){if(e.source==="mailbox")return i.testFromMailbox;let r=this._fileName?u(i.testFromFile,{name:this._fileName}):i.testFromAFile,n=e.checkedAs?u(i.testCheckedAs,{provider:e.checkedAs==="google"?i.testGmail:i.testOutlook}):i.testNotChecked;return`${r} ${n}`}_renderReading(e,r){let n=e.confidence===null?null:u(i.statsPercent,{percent:Math.round(e.confidence*100)});return l`<dl class="facts" data-reading=${r}>
        ${Q(i.testReader,Qc(e.reader))}
        ${Q(i.testKind,Ne(e.kind))}
        ${Q(i.testConfidence,n)} ${Q(i.testShop,e.merchant)}
        ${Q(i.testOrders,e.orderNumbers.join(", ")||null)}
        ${Q(i.testRecipient,e.recipient?Qn(Yi,e.recipient):null)}
        ${e.items.length?l`<dt>${i.testItems}</dt>
              <dd>
                <ul>
                  ${e.items.map(s=>l`<li>${s}</li>`)}
                </ul>
              </dd>`:d}
      </dl>
      ${e.shipments.length?e.shipments.map((s,a)=>l`<p class="sub-title">${u(i.testShipment,{number:a+1})}</p>
                ${this._renderShipment(s)}`):l`<p class="hint">${i.testNoShipment}</p>`}`}_renderShipment(e){let r=this.locale,n=e.carrier?$({carrier:e.carrier,carrier_name:null})??Ze(e.carrier):i.testNone,s=e.etaStart?P(e.etaStart,e.etaEnd??e.etaStart,r):null;return l`<dl class="facts">
      ${Q(i.testCarrier,n)}
      ${Q(i.testNumber,e.trackingNumber??i.testNone)}
      ${Q(i.testStatus,e.kind?Ne(e.kind):null)}
      ${Q(i.testExpected,s)}
      ${Q(i.testWindow,j(e.windowStart,e.windowEnd,r))}
      ${Q(i.testPickupPoint,e.pickupPoint)}
      ${Q(i.testCode,e.hasCode?i.testCodeFound:null)}
      ${Q(i.testCollectBy,e.collectBy?v(e.collectBy,r):null)}
      ${Q(i.testNextAttempt,e.nextAttempt?v(e.nextAttempt,r):null)}
    </dl>`}_renderAi(){let e=this._ai;return l`<section aria-labelledby="test-ai-title" data-ai-section>
      <h3 class="section-title" id="test-ai-title">${i.testAiTitle}</h3>
      <p class="hint" id="test-ai-hint">${i.testAiHint}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          data-ai
          aria-describedby="test-ai-hint"
          aria-disabled=${this._aiBusy?"true":"false"}
          @click=${this._readWithAi}
        >
          <ha-icon icon="mdi:robot-outline" aria-hidden="true"></ha-icon>${i.testAiRead}
        </button>
      </div>
      <p class="hint status" role="status" data-ai-status>${this._aiStatus()}</p>
      ${e?.reading?this._renderReading(e.reading,"ai"):d}
      ${e?.notes.length?l`<ul class="lines" data-ai-notes>
            ${e.notes.map(r=>l`<li>${Wo(r)}</li>`)}
          </ul>`:d}
    </section>`}_aiStatus(){if(this._aiBusy)return i.testAiReading;if(this._aiError)return this._aiError;let e=this._ai;if(!e)return"";let r=e.seconds===null?"":eu(e.seconds,this.locale),n="";return e.error?n=Xc(e.error):e.reading||(n=i.testAiRejected),[n,r].filter(Boolean).join(" ")}_renderSample(){let e=this._sample;return l`<section aria-labelledby="test-sample-title" data-sample-section>
      <h3 class="section-title" id="test-sample-title">${i.testSampleTitle}</h3>
      <p class="hint" id="test-sample-hint">${i.testSampleHint}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          data-sample
          aria-describedby="test-sample-hint"
          aria-disabled=${this._sampleBusy?"true":"false"}
          @click=${this._makeSample}
        >
          <ha-icon icon="mdi:incognito" aria-hidden="true"></ha-icon>${i.testSampleMake}
        </button>
      </div>
      <p class="hint status" role="status" data-sample-status>${this._sampleStatus()}</p>
      ${e&&!e.ok&&e.parts.length?l`<p class="sub-title" id="test-parts-title">${i.testSampleParts}</p>
            <ul class="lines" aria-labelledby="test-parts-title" data-parts>
              ${e.parts.map(r=>l`<li>${Yc(r)}</li>`)}
            </ul>`:d}
      ${e?.ok&&e.file?this._renderReview(e,e.file):d}
    </section>`}_sampleStatus(){if(this._sampleBusy)return i.testSampleMaking;if(this._sampleError)return this._sampleError;let e=this._sample;return e?e.ok?i.testSampleSame:ru(e.reason,this._test?.source??"mailbox"):""}_renderReview(e,r){return l`<div class="alert warning" data-sample-warning>
        <ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${i.testSampleWarning}</span>
      </div>
      <!-- Each text is the region, named by its title: the sections only group,
           so no two landmarks share a name. -->
      <div class="compare">
        <section>
          <p class="sub-title" id="test-original-title">${i.testSampleOriginal}</p>
          <div
            class="mail-text"
            role="region"
            tabindex="0"
            aria-labelledby="test-original-title"
            data-original
          >${e.originalText}</div>
        </section>
        <section>
          <p class="sub-title" id="test-copy-title">${i.testSampleCopy}</p>
          <div
            class="mail-text"
            role="region"
            tabindex="0"
            aria-labelledby="test-copy-title"
            data-sample-text
          >${e.sampleText}</div>
        </section>
      </div>
      ${e.replaced.length?l`<p class="sub-title" id="test-replaced-title">${i.testSampleReplaced}</p>
            <ul class="lines" aria-labelledby="test-replaced-title" data-replaced>
              ${e.replaced.map(n=>l`<li>${tu(n)}</li>`)}
            </ul>`:d}
      <div class="row-actions">
        ${this._shareable?l`<button type="button" class="btn" data-share @click=${this._share}>
              <ha-icon icon="mdi:share-variant" aria-hidden="true"></ha-icon>${i.testSampleShare}
            </button>`:d}
        <button type="button" class="btn primary" data-download @click=${this._download}>
          <ha-icon icon="mdi:download" aria-hidden="true"></ha-icon>${i.testSampleDownload}
        </button>
      </div>
      <p class="hint status" role="status" data-outcome>${this._outcomeText(r)}</p>`}_outcomeText(e){switch(this._outcome){case"downloaded":return u(i.testSampleDownloaded,{filename:e.filename});case"shared":return i.testSampleShared;case"share-failed":return i.testSampleShareFailed;default:return""}}};L("parcels-test-email-dialog",Yn);var Lt=class extends _e{static properties={_actionError:{state:!0}};_snapshots=new Mr(this);_hass=void 0;_hassKey=null;_locale=null;_localeKey="";constructor(){super(),this._actionError=null}get hass(){return this._hass}set hass(e){this._hass=e,this._snapshots.setConnection(e?.connection??null),this.toggleAttribute("dark",e?.themes?.darkMode===!0);let r=JSON.stringify([e?.language,e?.locale?.language,e?.locale?.time_format,e?.locale?.time_zone,e?.config?.time_zone,e?.user?.is_admin,e?.themes?.darkMode]);r!==this._hassKey&&(this._hassKey=r,this.requestUpdate()),this.hassChanged()}hassChanged(){}get snapshot(){return this._snapshots.snapshot}get locale(){let e=this._snapshots.snapshot?.settings.time_zone,r=`${this._hassKey??""}|${e??""}`;return(!this._locale||r!==this._localeKey)&&(this._locale=de(this._hass,e),this._localeKey=r),this._locale}async callService(e,r,n){let s=this._hass;if(!s)return!1;this._actionError=null;try{return await ye(s,e,r),!0}catch(a){return this._actionError=u(n,{message:H(a)}),!1}}renderBanners(){let{snapshot:e,error:r}=this._snapshots;return!r&&!this._actionError?d:l`<div class="banners">
      ${r?l`<div class="alert ${e?"warning":"error"}" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              ${u(e?i.refreshError:i.loadError,{message:r})}
            </span>
          </div>`:d}
      ${this._actionError?l`<div class="alert error" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${this._actionError}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissActionError}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:d}
    </div>`}renderLoading(){return this._snapshots.error?d:l`<p class="empty" role="status">${i.loading}</p>`}showActionError(e){this._actionError=e}keepFocus(e){this.updateComplete.then(()=>{!this.shadowRoot?.activeElement&&tt()&&e()?.focus()})}renderTestEmailDialog(){return l`<parcels-test-email-dialog
      .hass=${this.hass}
      .locale=${this.locale}
    ></parcels-test-email-dialog>`}testEmailDialog(){return this.renderRoot.querySelector("parcels-test-email-dialog")}returnFocusTo(e){return()=>{(e?.isConnected?e:this.messageFocusTarget())?.focus()}}_dismissActionError(){this._actionError=null,this.keepFocus(()=>this.messageFocusTarget())}},Be=class extends Lt{static properties={_busyParcels:{state:!0},_filter:{state:!0},_announcement:{state:!0}};_focusedParcel=null;_focusedReturn=null;constructor(){super(),this._busyParcels=new Set,this._filter=Rr(),this._announcement=""}setAppearance(e){e==="plain"?this.setAttribute("appearance","plain"):this.removeAttribute("appearance")}connectedCallback(){super.connectedCallback(),this._filter=Rr(),window.addEventListener(Tr,this._onFilterEvent),window.addEventListener("storage",this._onStorage),window.addEventListener("location-changed",this._onLocationChanged),window.addEventListener("popstate",this._onLocationChanged),window.addEventListener(Cr,this._onReviewDone)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(Tr,this._onFilterEvent),window.removeEventListener("storage",this._onStorage),window.removeEventListener("location-changed",this._onLocationChanged),window.removeEventListener("popstate",this._onLocationChanged),window.removeEventListener(Cr,this._onReviewDone)}setFilter(e){this._filter=e,wo(e)}filterParcels(e,r){let n=this._filter;if(n==="all")return r;let s={today:e.settings.today,timeZone:e.settings.time_zone};return r.filter(a=>ko(a,n,s))}filterReturns(e,r){let n=this._filter;if(n==="all")return r;let s={today:e.settings.today};return r.filter(a=>xo(a,n,s))}_candidates=null;possiblyFor(e){let r=this.snapshot;if(!r)return null;this._candidates?.snapshot!==r&&(this._candidates={snapshot:r,map:Gs(r.merge_suggestions)});let n=this._candidates.map,s=new Set(e.map(o=>o.id)),a=new Map;for(let o of e)for(let c of n.get(o.id)??[])s.has(c.id)||a.set(c.id,c);return a.size?Aa([...a.values()]):null}_onFilterEvent=e=>{let r=e.detail;Wn(r)&&(this._filter=r)};_onStorage=e=>{(e.key===null||e.key===Sr)&&(this._filter=Rr())};_onLocationChanged=()=>{this._openLinked()};_openLinked(){let e=this.snapshot;if(!e||!this.isConnected)return;let{pathname:r,search:n,hash:s}=window.location,a=Ya(n);if(a===n)return;window.history.replaceState(window.history.state,"",`${r}${a}${s}`);let o=Va(n);if(o?.kind==="parcel"){let c=e.parcels.find(p=>p.id===o.id);c&&this.openDetails(c,null)}else if(o?.kind==="return"){let c=e.returns.find(p=>p.id===o.id);c&&this.openReturn(c,null)}}willUpdate(e){super.willUpdate(e);let r=this.shadowRoot?.activeElement,n=r instanceof HTMLElement?r.closest(".chip"):null,s=r instanceof HTMLElement?r.closest("[data-not-mine]"):null;this._focusedParcel=n?.dataset.parcelId??s?.dataset.notMine??null,this._focusedReturn=n?.dataset.returnId??null}updated(e){super.updated(e),this._restoreFocus(),this._openLinked()}_restoreFocus(){let e=this._focusedParcel,r=this._focusedReturn;if(this._focusedParcel=null,this._focusedReturn=null,this.shadowRoot?.activeElement||!tt())return;let n=e!==null?yr(e):r!==null?In(r):null;n&&this.renderRoot.querySelector(n)?.focus()}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback], button.chip-main")}messageFocusTarget(){return this.renderRoot.querySelector("h2.title")??this.focusFallback()}_onReviewDone=e=>{let r=e.detail;if(e.defaultPrevented||this.hidden||!this.isConnected||!this.snapshot||!r)return;let n=null;if(r.parcels.length){for(let s of r.parcels)if(n=this.renderRoot.querySelector(yr(s)),n)break}else n=this.renderRoot.querySelector("h2.title")??this.focusFallback();n&&(n.focus(),this.shadowRoot?.activeElement===n&&(e.preventDefault(),r.message&&this.announce(r.message)))};announce(e){this._announcement="",this.updateComplete.then(()=>{this._announcement=e})}renderAnnouncement(){return l`<div class="sr-only" role="status">${this._announcement}</div>`}openDetails=(e,r,n={})=>{this.renderRoot.querySelector("parcels-details-dialog")?.open(e.id,()=>{(r?.isConnected?r:this.renderRoot.querySelector(yr(e.id))??this.focusFallback())?.focus()},n)};addNumber=(e,r)=>{this.openDetails(e,r,{mode:"number"})};openReturn=(e,r)=>{this.renderRoot.querySelector("parcels-return-dialog")?.open(e.id,()=>{(r?.isConnected?r:this.renderRoot.querySelector(In(e.id))??this.focusFallback())?.focus()})};undoMerge=e=>{this._parcelAction(e.id,"undo_merge",{parcel_id:e.id},i.undoFailed)};keepMerge=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_merge:!0},i.keepFailed)};undoInferred=e=>{this._parcelAction(e.id,"undo_delivery",{parcel_id:e.id},i.undoInferredFailed)};keepInferred=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_delivery:!0},i.keepInferredFailed)};renderDetailsDialog(){return l`<parcels-details-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-return=${this._onOpenReturn}
      @parcels-test-email=${this._onTestEmail}
    ></parcels-details-dialog>${this.renderTestEmailDialog()}`}_onTestEmail(e){let{pick:r,opener:n}=e.detail;this.testEmailDialog()?.open(r,this.returnFocusTo(n))}renderReturnDialog(){return l`<parcels-return-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-parcel=${this._onOpenParcel}
    ></parcels-return-dialog>`}_opener(){let e=this.shadowRoot?.activeElement;return e instanceof HTMLElement?e:this.focusFallback()}_onOpenParcel(e){let r=this.snapshot?.parcels.find(s=>s.id===e.detail),n=this._opener();r&&n&&this.openDetails(r,n)}_onOpenReturn(e){let r=this.snapshot?.returns.find(s=>s.id===e.detail),n=this._opener();r&&n&&this.openReturn(r,n)}async _parcelAction(e,r,n,s){if(!this._busyParcels.has(e)){this._busyParcels=new Set([...this._busyParcels,e]);try{await this.callService(r,n,s)}finally{let a=new Set(this._busyParcels);a.delete(e),this._busyParcels=a}}}_onDialogError(e){this.showActionError(e.detail)}};function tt(){let t=document.activeElement;return!t||t===document.body}function Dr(t){if(typeof t!="object"||t===null||Array.isArray(t))throw new Error(i.configInvalid);return t}function Fr(t){let e=t.title;if(e!=null){if(typeof e!="string")throw new Error(i.configTitle);return e.trim()}}function Hr(t){return typeof t.type=="string"?t.type:""}function Ko(t){let e=t.appearance??"card";if(e!=="card"&&e!=="plain")throw new Error(i.configAppearance);return e}function Zn(t){let e=Dr(t),r=e.show_archived??!0;if(typeof r!="boolean")throw new Error(i.configShowArchived);return{type:Hr(e),title:Fr(e),show_archived:r}}function Jn(t){let e=Dr(t);return{type:Hr(e),title:Fr(e),appearance:Ko(e)}}function Xn(t){let e=Dr(t);return{type:Hr(e),title:Fr(e)}}var iu=/^person\.[a-z0-9_]+$/;function ei(t){let e=Dr(t),r=e.person??null;if(r!==null&&(typeof r!="string"||!iu.test(r)))throw new Error(i.configPerson);let n=e.hide_when_empty??!0;if(typeof n!="boolean")throw new Error(i.configHideWhenEmpty);return{type:Hr(e),title:Fr(e),person:r,hide_when_empty:n,appearance:Ko(e)}}function ze(t,e){return t===void 0?e:t||null}var su=600,au=616,ou={weekday:"short"},lu={day:"numeric"},du={weekday:"long",day:"numeric",month:"long"},cu={weekday:"long",day:"numeric",month:"short"},ti=class extends Be{static properties={_config:{state:!0},_weekOffset:{state:!0},_narrow:{state:!0},_refreshing:{state:!0}};static styles=[O,st,T`
      .heading {
        flex: 1 1 12rem;
        min-width: 0;
      }
      .range {
        margin: 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .title + .range {
        margin-top: 2px;
      }
      .attention {
        margin: 2px 0 0;
        font-size: 0.875rem;
        color: var(--primary-text-color, #212121);
      }
      .attention .link-btn {
        color: inherit;
      }
      .attention .link-btn:first-child {
        margin-inline-start: -4px;
      }
      .attention .attention-link,
      .day.late-group .day-label {
        /* As the chips' "Late" line: at least 4.5:1, light and dark. */
        color: color-mix(in srgb, var(--error-color, #db4437) 40%, var(--primary-text-color, #212121));
      }
      .controls {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 4px 8px;
      }
      .nav {
        display: flex;
        align-items: center;
        gap: 2px;
      }
      .spin {
        animation: spin 1s linear infinite;
      }
      @keyframes spin {
        to {
          transform: rotate(360deg);
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .spin {
          animation: none;
        }
      }

      .grid {
        display: grid;
        row-gap: 6px;
        padding: 4px 12px 16px;
      }
      .day-bg {
        grid-row: 1 / -1;
        border-inline-start: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .day-bg:first-child {
        border-inline-start-color: transparent;
      }
      .day-bg.today {
        border-radius: 8px;
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .day-head {
        grid-row: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 2px;
        min-width: 0;
        padding: 6px 0 2px;
        font-size: 0.75rem;
        color: var(--secondary-text-color, #727272);
      }
      .day-head .dow {
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .day-head .dom {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 28px;
        height: 28px;
        border-radius: 14px;
        color: var(--primary-text-color, #212121);
        font-size: 0.9375rem;
        font-weight: 500;
      }
      .day-head.today .dow {
        color: var(--primary-color, #03a9f4);
        font-weight: 600;
      }
      .day-head.today .dom {
        background: var(--primary-color, #03a9f4);
        color: var(--text-primary-color, #fff);
      }
      .grid .chip {
        align-self: start;
        margin: 0 3px;
      }
      .grid .chip.cont-before {
        margin-inline-start: 0;
      }
      .grid .chip.cont-after {
        margin-inline-end: 0;
      }
      .week-empty {
        grid-column: 1 / -1;
        grid-row: 2;
        margin: 0;
        padding: 16px 0;
        color: var(--secondary-text-color, #727272);
        text-align: center;
      }
      .week-empty.stacked {
        padding: 8px 16px;
      }
      .later {
        margin: 0;
        padding: 4px 16px 12px;
        font-size: 0.875rem;
      }
      .filters {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        padding: 0 16px 8px;
      }

      .days {
        display: flex;
        flex-direction: column;
        gap: 2px;
        margin: 0;
        padding: 4px 12px 16px;
        list-style: none;
      }
      .day {
        display: flex;
        flex-direction: column;
        gap: 6px;
        padding: 8px;
        border-radius: 8px;
      }
      .day.compact {
        flex-direction: row;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        padding: 4px 8px;
      }
      .day.today {
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .day-label {
        display: flex;
        align-items: center;
        gap: 6px;
        margin: 0;
        font-size: 0.875rem;
        font-weight: 500;
      }
      .day.compact .day-label {
        font-weight: 400;
        color: var(--secondary-text-color, #727272);
      }
      .day.compact .muted {
        font-size: 0.8125rem;
      }
      .day.today .day-label {
        color: var(--primary-color, #03a9f4);
      }
      .day-chips {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
    `];_resizeObserver=null;_resizeFrame=0;_layoutCache=null;_attentionCache=null;constructor(){super(),this._config=Zn({}),this._weekOffset=0,this._narrow=!1,this._refreshing=!1}static getStubConfig(){return{}}setConfig(e){this._config=Zn(e)}getCardSize(){let e=this._layout();if(!e)return 4;if(this._narrow){let r=e.perDay.reduce((s,a)=>s+a.length,0);return 9+(e.items.some(De)?1:0)+r}return 3+Math.max(1,e.lanes)}getGridOptions(){return{columns:"full",rows:"auto",min_columns:6}}connectedCallback(){super.connectedCallback(),typeof ResizeObserver<"u"&&(this._resizeObserver??=new ResizeObserver(e=>{let r=e[e.length-1]?.contentRect.width??0;cancelAnimationFrame(this._resizeFrame),this._resizeFrame=requestAnimationFrame(()=>this._measure(r))}),this._resizeObserver.observe(this))}disconnectedCallback(){super.disconnectedCallback(),this._resizeObserver?.disconnect(),cancelAnimationFrame(this._resizeFrame)}firstUpdated(e){super.firstUpdated(e),this._measure(this.getBoundingClientRect().width)}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback]")}_measure(e){e<=0||(e<su?this._narrow=!0:e>=au&&(this._narrow=!1))}_monday(e){return ee(Te(e.settings.today),7*this._weekOffset)}_layout(){let e=this.snapshot;if(!e)return null;let r=this._monday(e),n=this._config.show_archived,s=this._filter,a=this._layoutCache;if(a&&a.snapshot===e&&a.monday===r&&a.showArchived===n&&a.filter===s)return a.layout;let o=la(this.filterParcels(e,e.parcels),r,{today:e.settings.today,timeZone:e.settings.time_zone},{showArchived:n},this.filterReturns(e,e.returns));return this._layoutCache={snapshot:e,monday:r,showArchived:n,filter:s,layout:o},o}render(){let e=this.snapshot,r=this._layout(),n=ze(this._config.title,i.defaultWeekTitle),s=r?P(r.start,r.end,this.locale,gs):"";return l`<ha-card>
        <div class="header">
          <div class="heading">
            ${n?l`<h2 class="title" tabindex="-1">${n}</h2>`:d}
            ${s?l`<p class="range" aria-live="polite">${s}</p>`:d}
            ${e?this._renderAttention(e):d}
          </div>
          <div class="controls">
            <div class="nav" role="group" aria-label=${i.weekNavigation}>
              <button
                type="button"
                class="icon-btn"
                aria-label=${i.previousWeek}
                title=${i.previousWeek}
                @click=${this._previousWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-left" aria-hidden="true"></ha-icon>
              </button>
              <button type="button" class="btn" title=${i.goToToday} @click=${this._thisWeek}>
                ${i.today}
              </button>
              <button
                type="button"
                class="icon-btn"
                aria-label=${i.nextWeek}
                title=${i.nextWeek}
                @click=${this._nextWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-right" aria-hidden="true"></ha-icon>
              </button>
            </div>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.refresh}
              title=${i.refresh}
              aria-disabled=${this._refreshing?"true":"false"}
              @click=${this._refresh}
            >
              <ha-icon
                class=${this._refreshing?"spin":""}
                icon="mdi:refresh"
                aria-hidden="true"
              ></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.searchParcels}
              title=${i.searchParcels}
              aria-haspopup="dialog"
              data-search
              @click=${this._openSearch}
            >
              <ha-icon icon="mdi:magnify" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.calendarFeed}
              title=${i.calendarFeed}
              aria-haspopup="dialog"
              data-calendar-feed
              @click=${this._openFeed}
            >
              <ha-icon icon="mdi:calendar-export" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.exportParcels}
              title=${i.exportParcels}
              aria-haspopup="dialog"
              data-export
              @click=${this._openExport}
            >
              <ha-icon icon="mdi:file-download-outline" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.statistics}
              title=${i.statistics}
              aria-haspopup="dialog"
              data-statistics
              @click=${this._openStatistics}
            >
              <ha-icon icon="mdi:chart-box-outline" aria-hidden="true"></ha-icon>
            </button>
            <button type="button" class="btn" data-focus-fallback @click=${this._openAdd}>
              <ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon>${i.addParcel}
            </button>
          </div>
        </div>
        ${this._renderFilters()} ${this.renderBanners()}
        ${e&&r?l`${this._narrow?this._renderStacked(e,r,s):this._renderGrid(e,r,s)}${this._renderLater(e,r)}${this._renderNotMine(e,r)}`:l`<div class="content">${this.renderLoading()}</div>`}
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}
      <parcels-add-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-add-dialog>
      <parcels-feed-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-feed-dialog>
      <parcels-search-dialog
        .parcels=${e?.parcels??[]}
        .locale=${this.locale}
        .timeZone=${e?.settings.time_zone??"UTC"}
        .onOpen=${this.openDetails}
      ></parcels-search-dialog>
      <parcels-export-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-export-dialog>
      <parcels-stats-dialog
        .hass=${this.hass}
        .locale=${this.locale}
        @parcels-error=${this._onAddError}
      ></parcels-stats-dialog>`}_renderAttention(e){let r=this._attentionCount(e),n=e.settings.user_is_admin?Mo(e):e.merge_suggestions.length;if(r===0&&n===0)return d;let s=r?l`<button
          type="button"
          class="link-btn attention-link"
          title=${i.attentionLabel}
          @click=${this._showAttention}
        >
          ${r===1?i.attentionOne:u(i.attentionMany,{count:r})}
        </button>`:d,a=n?l`<button
          type="button"
          class="link-btn"
          title=${i.attentionReviewLabel}
          @click=${this._showReview}
        >
          ${n===1?i.attentionReviewOne:u(i.attentionReview,{count:n})}
        </button>`:d,o=r&&n?l`<span aria-hidden="true"> · </span>`:d;return l`<p class="attention">${s}${o}${a}</p>`}_attentionCount(e){let r=this._attentionCache;if(r&&r.snapshot===e)return r.count;let n={today:e.settings.today,timeZone:e.settings.time_zone},s=ca(e.parcels,n);return this._attentionCache={snapshot:e,count:s},s}_showAttention(){this.setFilter("attention"),this._thisWeek(),this._focusAttention()}_focusAttention(){this.updateComplete.then(()=>{let e=this.renderRoot.querySelector(".chip.attention");e?.scrollIntoView?.({block:"nearest"}),e?.querySelector("button.chip-main")?.focus({preventScroll:!0})})}_renderLater(e,r){if(this._filter!=="attention")return d;let n={today:e.settings.today,timeZone:e.settings.time_zone},s=ua(e.parcels,r.end,n);if(!s)return d;let{count:a,first:o}=s,c=Z(Te(e.settings.today),Te(o))/7;return l`<p class="later">
      <button
        type="button"
        class="link-btn"
        title=${i.attentionLaterLabel}
        @click=${()=>this._showWeek(c)}
      >
        ${a===1?i.attentionLaterOne:u(i.attentionLater,{count:a})}
      </button>
    </p>`}_renderNotMine(e,r){let n={today:e.settings.today,timeZone:e.settings.time_zone},s=da(e.parcels,r.start,n);return s.length?l`<p class="later not-mine">
      ${i.notMineLine}
      ${q(s,a=>a.id,(a,o)=>{let c=x(a);return l`${o?l`<span aria-hidden="true"> · </span>`:d}<button
              type="button"
              class="link-btn"
              title=${i.notMineOpenTitle}
              aria-label=${u(i.notMineOpenLabel,{title:c})}
              data-not-mine=${a.id}
              @click=${p=>this.openDetails(a,p.currentTarget)}
            >
              ${c}
            </button>`})}
    </p>`:d}_showWeek(e){this._weekOffset=e,this._focusAttention()}_showReview(){Oo()||this.showActionError(i.reviewCardMissing)}_renderGrid(e,r,n){let s=this.locale,a=e.settings.today,o=r.items.length===0,p={"grid-template-columns":r.busy.map(h=>h||o?"minmax(0, 1fr)":"minmax(0, 0.6fr)").join(" "),"grid-template-rows":`auto repeat(${Math.max(1,r.lanes)}, auto)`};return l`<div
      class="grid"
      role="group"
      aria-label=${u(i.weekOf,{range:n})}
      style=${ne(p)}
    >
      ${r.days.map((h,g)=>l`<div
            class="day-bg ${h===a?"today":""}"
            style=${ne({"grid-column":String(g+1)})}
            aria-hidden="true"
          ></div>`)}
      ${r.days.map((h,g)=>l`<div
            class="day-head ${h===a?"today":""}"
            style=${ne({"grid-column":String(g+1)})}
            aria-current=${h===a?"date":d}
          >
            <span class="dow" aria-hidden="true">${v(h,s,ou)}</span>
            <span class="dom" aria-hidden="true">${v(h,s,lu)}</span>
            <span class="sr-only">${v(h,s,du)}</span>
          </div>`)}
      ${o?l`<p class="week-empty">${this._emptyText()}</p>`:d}
      ${q(r.items,mr,h=>this._chip(h,!1,{"grid-column":`${h.startCol+1} / ${h.endCol+2}`,"grid-row":String(h.lane+2)}))}
    </div>`}_renderStacked(e,r,n){let s=this.locale,a=e.settings.today,o=this._filter!=="all"&&r.items.length===0;return l`${o?l`<p class="week-empty stacked">${this._emptyText()}</p>`:d}
      <ol class="days" aria-label=${u(i.weekOf,{range:n})}>
      ${r.days.map((c,p)=>{let h=r.perDay[p]??[],g=h.filter(De),m=g.length?h.filter(_=>!De(_)):h,f=c===a;return l`${g.length?this._renderLateGroup(g,p):d}<li
          class="day ${m.length?"":"compact"} ${f?"today":""}"
          aria-current=${f?"date":d}
        >
          <p class="day-label">
            ${v(c,s,cu)}${f?l`<span class="badge info">${i.todayTag}</span>`:d}
          </p>
          ${m.length?l`<ul class="day-chips">
                ${q(m,mr,_=>l`<li>${this._chip(_,!0,void 0,p)}</li>`)}
              </ul>`:l`<span class="muted">${i.noDeliveriesThisDay}</span>`}
        </li>`})}
    </ol>`}_renderLateGroup(e,r){return l`<li class="day late-group">
      <p class="day-label">${i.lateGroup}</p>
      <ul class="day-chips">
        ${q(e,mr,n=>l`<li>${this._chip(n,!0,void 0,r)}</li>`)}
      </ul>
    </li>`}_chip(e,r,n,s){if(e.type==="return")return vr(e.ret,{locale:this.locale,today:this.snapshot?.settings.today??"",position:n,onOpen:this.openReturn});let a=e.continuesBefore&&(!r||s===e.startCol),o=e.continuesAfter&&(!r||s===e.endCol);return ht(e.parcel,{locale:this.locale,placement:e.placement,continuesBefore:a,continuesAfter:o,showRange:r,members:e.members,possibly:this.possiblyFor(e.members),busy:e.members.some(c=>this._busyParcels.has(c.id)),position:n,onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}_renderFilters(){return l`<div class="filters" role="group" aria-label=${i.filterLabel}>
      ${zn.map(e=>l`<button
            type="button"
            class="filter-btn"
            aria-pressed=${this._filter===e?"true":"false"}
            title=${yo[e]??d}
            @click=${()=>this.setFilter(e)}
          >
            ${$r[e]}
          </button>`)}
    </div>`}_emptyText(){return this._filter==="all"?i.noDeliveriesThisWeek:i.filterEmptyWeek}_previousWeek(){this._weekOffset-=1}_nextWeek(){this._weekOffset+=1}_thisWeek(){this._weekOffset=0}async _refresh(){if(!this._refreshing){this._refreshing=!0;try{await this.callService("refresh",{},i.refreshFailed)}finally{this._refreshing=!1}}}_openAdd(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-add-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openFeed(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-feed-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openSearch(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-search-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openExport(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-export-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openStatistics(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-stats-dialog")?.open(()=>{r.isConnected&&r.focus()})}_onAddError(e){this.showActionError(e.detail)}};L("parcels-week-card",ti);Le("parcels-week-card",i.weekCardName,i.weekCardDescription);var ri=class extends Be{static properties={_config:{state:!0}};static styles=[O,st,Jt,T`
      .list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .content:focus {
        outline: none;
      }
      .filter-note {
        margin: 0 0 8px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
    `];_listCache=null;constructor(){super(),this._config=Jn({})}static getStubConfig(){return{}}setConfig(e){this._config=Jn(e),this.setAppearance(this._config.appearance)}getCardSize(){let e=this._list()?.boxes;return e?1+Math.max(1,e.length):3}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}focusFallback(){return this.renderRoot.querySelector("button.chip-main")??this.renderRoot.querySelector(".content")}_list(){let e=this.snapshot;if(!e)return null;let r=this._filter,n=this._listCache;if(n?.snapshot===e&&n.filter===r)return n;let s=zs(e.parcels),a=this.filterParcels(e,s);return this._listCache={snapshot:e,filter:r,boxes:dr(a),hidden:s.length-a.length},this._listCache}render(){let e=this._list(),r=ze(this._config.title,i.defaultListTitle);return l`<ha-card>
        ${r?l`<div class="header"><h2 class="title" tabindex="-1">${r}</h2></div>`:d}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderList(e.boxes,e.hidden):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderFilterNote(e){return e===0||this._filter==="all"?d:l`<p class="filter-note">
      ${u(i.filterNote,{filter:$r[this._filter]})} ·
      <button type="button" class="link-btn" @click=${this._showAll}>${i.filterShowAll}</button>
    </p>`}_showAll=()=>{this.setFilter("all")};_renderList(e,r){if(!e.length)return l`${this._renderFilterNote(r)}
        <p class="empty">${r>0?i.noUndatedMatch:i.noUndatedParcels}</p>`;let n=this.locale;return l`${this._renderFilterNote(r)}
      <ul class="list">
      ${q(e,s=>s.parcel.id,({parcel:s,members:a})=>l`<li>
            ${ht(s,{locale:n,showStatus:!0,showEstimate:!0,statusIcon:this._config.appearance==="plain",members:a,possibly:this.possiblyFor(a),busy:a.some(o=>this._busyParcels.has(o.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
          </li>`)}
    </ul>`}};L("parcels-list-card",ri);Le("parcels-list-card",i.listCardName,i.listCardDescription);function uu(t){let{owners:e,recipient:r}=t;return t.private?e:r&&!e.includes(r)?[...e,r]:e}function Go(t,e){return e===null||t.length===0||t.includes(e)}function Vo(t){return t.window_start??t.window_end??"~"}function We(t,e){return t<e?-1:t>e?1:0}function pu(t,e){return+(e.placement.kind==="late")-+(t.placement.kind==="late")||We(Vo(t.parcel),Vo(e.parcel))||We(x(t.parcel).toLowerCase(),x(e.parcel).toLowerCase())||We(t.parcel.id,e.parcel.id)}function hu(t,e,r){if(!ae(t)||lt(t))return null;let n=I(t),s=C(t.status_time,r),a=t.status==="attempted"?t.next_attempt:null,o={parcel:t,from:null,windowStart:null,windowEnd:null,attempt:!1,more:0};if(a&&(!n||!s||y(n.end,s)<=0))return y(a,e)>0?{...o,day:a,attempt:!0}:null;if(!n||y(n.end,e)<=0)return null;let c=n.start===n.end;return{...o,day:n.end,from:c?null:n.start,windowStart:c?t.window_start:null,windowEnd:c?t.window_end:null}}function mu(t,e,r){let n=t.map(o=>hu(o,e,r)).filter(o=>o!==null).sort((o,c)=>y(o.day,c.day)||We(o.windowStart??o.windowEnd??"~",c.windowStart??c.windowEnd??"~")||We(x(o.parcel).toLowerCase(),x(c.parcel).toLowerCase())||We(o.parcel.id,c.parcel.id)),s=n[0];if(!s)return null;let a=new Set(n.filter(o=>o.day===s.day).map(o=>o.parcel.shipment_group??o.parcel.id));return{...s,more:a.size-1}}function Yo(t,e){return t!==null&&y(t.from,e)<=0&&y(t.to,e)>=0}function Qo(t,e){let{today:r,time_zone:n}=t.settings,s={today:r,timeZone:n},a=t.parcels.filter(m=>!m.archived&&Go(uu(m),e)),o=new Map,c=[],p=[];for(let m of a){let f=m.status==="out_for_delivery"&&C(m.status_time,n)===r,_=Re(m,s);f&&!Yo(_,r)&&(_={kind:"eta",from:r,to:r}),Yo(_,r)&&(f||_.kind!=="eta"||_.to===r)?(o.set(m.id,_),c.push(m)):p.push(m)}let h=dr(c).map(m=>({...m,placement:o.get(m.parcel.id)})).sort(pu),g=t.returns.filter(m=>!m.archived&&m.day===r&&Go(m.owners,e)).sort((m,f)=>We(me(m).toLowerCase(),me(f).toLowerCase())||We(m.id,f.id));return{boxes:h,returns:g,next:mu(p,r,n)}}function ni(t){return t.boxes.length===0&&t.returns.length===0&&t.next===null}function Zo(t,e){return t===ee(e,1)}var fu="card-visibility-changed",ii=class extends Be{static properties={_config:{state:!0},preview:{type:Boolean},editMode:{type:Boolean}};static styles=[O,st,Jt,T`
      .list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .content:focus {
        outline: none;
      }
      .next {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 4px;
        margin: 10px 0 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .list + .next,
      .empty + .next {
        padding-top: 8px;
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .next-label {
        font-weight: 500;
        color: var(--primary-text-color, #212121);
      }
      .next-title {
        font-size: inherit;
      }
      .note {
        margin: 8px 0 0;
        font-size: 0.8125rem;
        font-style: italic;
        color: var(--secondary-text-color, #727272);
      }
      :host([appearance="plain"]) .list + .next,
      :host([appearance="plain"]) .empty + .next {
        padding-top: 0;
        border-top: none;
      }
      :host([appearance="plain"]) .next .link-btn {
        padding: 0;
        color: var(--primary-text-color, #212121);
        text-align: start;
        text-decoration: none;
      }
      :host([appearance="plain"]) .next .link-btn:hover,
      :host([appearance="plain"]) .next .link-btn:focus-visible {
        text-decoration: underline;
      }
    `];connectedWhileHidden=!0;_viewCache=null;constructor(){super(),this._config=ei({}),this.preview=!1,this.editMode=!1}static getStubConfig(){return{}}setConfig(e){this._config=ei(e),this.setAppearance(this._config.appearance)}getCardSize(){if(this._shouldHide())return 0;let e=this._view();return e?1+Math.max(1,e.boxes.length+e.returns.length)+(e.next?1:0):2}getGridOptions(){return{columns:12,rows:"auto",min_columns:3}}_view(){let e=this.snapshot;if(!e)return null;let r=this._config.person,n=this._viewCache;if(n?.snapshot===e&&n.person===r)return n.view;let s=Qo(e,r);return this._viewCache={snapshot:e,person:r,view:s},s}_settingUp(){if(this.preview||this.editMode)return!0;let e=this.parentNode;return(e?.host??e)?.localName!=="hui-card"}_shouldHide(){if(!this._config.hide_when_empty||this._settingUp())return!1;let e=this._view();return e?ni(e):this._snapshots.error===null}connectedCallback(){super.connectedCallback(),this.requestUpdate()}updated(e){super.updated(e),this._syncHidden()}_syncHidden(){let e=this._shouldHide();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent(fu,{bubbles:!0,composed:!0,detail:{value:!e}})))}render(){if(this._shouldHide())return d;let e=this._view(),r=ze(this._config.title,i.defaultTodayTitle);return l`<ha-card>
        ${r?l`<div class="header">
                <h2 class="title" tabindex="-1">${r}</h2>
              </div>`:d}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderView(e):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderView(e){let n=this.snapshot.settings.today,s=this.locale,a=e.boxes.length===0&&e.returns.length===0,o=this._settingUp();return l`${a?l`<p class="empty">${i.todayNothing}</p>`:l`<ul class="list">
            ${q(e.boxes,c=>c.parcel.id,({parcel:c,members:p,placement:h})=>l`<li>
                  ${ht(c,{locale:s,placement:h,showStatus:!0,statusIcon:this._config.appearance==="plain",members:p,possibly:this.possiblyFor(p),busy:p.some(g=>this._busyParcels.has(g.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
                </li>`)}
            ${q(e.returns,c=>c.id,c=>l`<li>${vr(c,{locale:s,today:n,onOpen:this.openReturn})}</li>`)}
          </ul>`}
    ${e.next?this._renderNext(e.next,n):d}
    ${o&&this._config.hide_when_empty&&ni(e)?l`<p class="note">${i.todayHiddenNote}</p>`:d}`}_renderNext(e,r){let n=this.locale,s=e.from?P(e.from,e.day,n):Zo(e.day,r)?i.tomorrow:v(e.day,n),a=j(e.windowStart,e.windowEnd,n);a&&(s=`${s} ${a}`),e.attempt&&(s=`${s} \xB7 ${i.nextAttempt}`);let o=x(e.parcel),c=e.parcel;return l`<p class="next">
      <span class="next-label">${i.todayNext}</span>
      ${c.restricted?l`<span class="next-title">${o}</span>`:l`<button
              type="button"
              class="link-btn next-title"
              aria-haspopup="dialog"
              data-next=${c.id}
              @click=${p=>this.openDetails(c,p.currentTarget)}
            >
              ${o}
            </button>`}
      <span class="next-when">· ${s}</span>
      ${e.more?l`<span class="next-more">${u(i.todayNextMore,{count:e.more})}</span>`:d}
    </p>`}};L("parcels-today-card",ii);Le("parcels-today-card",i.todayCardName,i.todayCardDescription);var Ee="unread-emails";function Ot(t){return`ignored-sender:${t}`}function Ur(t){return t.sender_org||t.sender_domain||t.sender}function gu(t){let e=t.suggestion;return e?t.fill?!0:e.carrier&&!Object.hasOwn(Se,e.carrier)?!1:e.kind==="customer_return"||e.tracking_numbers.length>0||e.order_numbers.length>0||!!e.amazon_shipment_id||!!e.reference:!1}var gt=["review","filtered"],_u=new Set(["not_parcel","unknown"]),Jo="payment_request",bu="order_news",yu={weekday:"short",day:"numeric",month:"short"};function Xo(t){return U(t.received??t.created)??-1/0}function el(t){return[...t].sort((e,r)=>Xo(r)-Xo(e)||(e.id<r.id?-1:e.id>r.id?1:0))}function vu(t){return[...t].sort((e,r)=>(r.day??"").localeCompare(e.day??"")||(e.id<r.id?-1:e.id>r.id?1:0))}function si(t,e){if(!t.has(e))return t;let r=new Map(t);return r.delete(e),r}function wu(t,e){let r=typeof t=="object"&&t!==null?t.parcel_id:void 0;return typeof r=="string"?[r]:e}var ai=class extends Lt{static properties={_config:{state:!0},_tab:{state:!0},_editing:{state:!0},_editForm:{state:!0},_editProblem:{state:!0},_busyItems:{state:!0},_itemErrors:{state:!0},_hidden:{state:!0},_confirmClearAll:{state:!0},_confirmTrust:{state:!0},_confirmIgnore:{state:!0},_status:{state:!0},_handingOff:{state:!0},_staying:{state:!0}};static styles=[O,T`
      .owner-tools {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        padding: 0 16px 16px;
      }
      .owner-tools .hint {
        flex-basis: 100%;
        margin: 0;
      }
      .tabs {
        display: flex;
        gap: 4px;
        padding: 0 12px;
        border-bottom: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .tab {
        min-height: 44px;
        padding: 0 12px;
        border: none;
        border-bottom: 2px solid transparent;
        background: none;
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
        font-weight: 500;
        cursor: pointer;
      }
      .tab:hover {
        color: var(--primary-text-color, #212121);
      }
      .tab[aria-selected="true"] {
        border-bottom-color: var(--primary-color, #03a9f4);
        color: var(--primary-color, #03a9f4);
      }
      .panel {
        padding: 12px 16px 16px;
      }
      .panel:focus-visible {
        outline-offset: -2px;
      }
      .items {
        display: flex;
        flex-direction: column;
        gap: 12px;
      }
      .item {
        padding: 12px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 12px;
      }
      .item:focus-visible {
        outline-offset: 0;
      }
      .item-head {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
        overflow-wrap: anywhere;
      }
      .sender {
        font-weight: 500;
        color: var(--primary-text-color, #212121);
      }
      .subject {
        margin: 4px 0 0;
        font-size: 1rem;
        font-weight: 500;
        line-height: 1.35;
        overflow-wrap: anywhere;
      }
      .meta {
        margin: 4px 0 0;
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
        overflow-wrap: anywhere;
      }
      .block {
        display: block;
      }
      .section-label {
        margin: 12px 0 4px;
        font-size: 0.8125rem;
        font-weight: 600;
        color: var(--secondary-text-color, #727272);
      }
      .facts {
        display: grid;
        grid-template-columns: minmax(6rem, max-content) minmax(0, 1fr);
        gap: 4px 12px;
        margin: 0;
        font-size: 0.875rem;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .edit-form {
        display: flex;
        flex-direction: column;
        gap: 12px;
        margin-top: 12px;
      }
      .edit-form .alert {
        margin: 0;
      }
      .filtered-hint,
      .queue-hint {
        margin-bottom: 12px;
      }
      .clear-all {
        margin: 0 0 12px;
      }
      .confirm {
        margin-bottom: 12px;
        padding: 12px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 12px;
      }
      .confirm p {
        margin: 0;
      }
      .item .confirm {
        margin: 12px 0 0;
      }
      .action-status .alert {
        margin: 0 0 12px;
      }
      .checks {
        margin-top: 8px;
        font-size: 0.875rem;
      }
      .checks summary {
        padding: 12px 0;
        cursor: pointer;
        color: var(--secondary-text-color, #727272);
      }
      .checks .codes {
        margin: 0;
        padding-inline-start: 20px;
      }
      .candidates {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .candidate {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 8px;
        border-radius: 8px;
        background: var(--secondary-background-color, rgba(0, 0, 0, 0.04));
        overflow-wrap: anywhere;
      }
      .candidate .grow {
        flex: 1;
        min-width: 0;
      }
      .ignored {
        margin-top: 16px;
      }
      .ignored .hint {
        margin: 0;
      }
      .subject-lines {
        margin: 4px 0 8px;
        font-size: 0.875rem;
      }
      .items-line {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    `];connectedWhileHidden=!0;_focusedItem=null;_listCache=null;_visibleCache=null;_clearingAll=!1;_decision=null;_handOffPending=!1;_boxFollowUp=null;constructor(){super(),this._config=Xn({}),this._tab="review",this._editing=null,this._editForm=nn(null),this._editProblem=null,this._busyItems=new Set,this._itemErrors=new Map,this._hidden=new Map,this._confirmClearAll=!1,this._confirmTrust=null,this._confirmIgnore=null,this._status=null,this._handingOff=!1,this._staying=!1}static getStubConfig(){return{}}setConfig(e){this._config=Xn(e)}getCardSize(){if(!this._visible())return 0;let e=this._visibleLists();if(!e)return 3;let r=this._shownTab(),n=r==="review"?e.review.length+e.suggestions.length+(this._unreadEmails()?1:0):e.filtered.length,s=r==="filtered"?this._ignoredSenders().length:0;return 2+2*Math.max(1,n)+(s?2+s:0)}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}hassChanged(){this._syncVisibility()}connectedCallback(){super.connectedCallback(),window.addEventListener(Ar,this._onShowReview)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(Ar,this._onShowReview)}_onShowReview=e=>{e.defaultPrevented||!this._visible()||(e.preventDefault(),this._tab="review",this.scrollIntoView?.({block:"start"}),this.updateComplete.then(()=>this.renderRoot.querySelector("#tab-review, #panel-review")?.focus({preventScroll:!0})))};_admin(){let e=this.snapshot;return e?e.settings.user_is_admin:this.hass?.user?.is_admin===!0}_hasContent(){let e=this.snapshot;return this._admin()||e!==null&&(e.merge_suggestions.length>0||this._actionError!==null||this._status!==null)}_visible(){return this._handingOff||this._staying||this._hasContent()}_shownTab(){return this._admin()?this._tab:"review"}_syncVisibility(){let e=!this._visible();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent("card-visibility-changed",{bubbles:!0,composed:!0,detail:{value:!e}})))}_lists(){let e=this.snapshot;return e?(this._listCache?.snapshot!==e&&(this._listCache={snapshot:e,review:el(e.review),suggestions:vu(e.merge_suggestions),filtered:el(e.filtered)}),this._listCache):null}_visibleLists(){let e=this._lists();if(!e)return null;let r=this._hidden;if(this._visibleCache?.lists!==e||this._visibleCache.hidden!==r){let n=this.snapshot;this._visibleCache={lists:e,hidden:r,visible:{review:Pr(e.review,r,n),suggestions:Pr(e.suggestions,r,n),filtered:Pr(e.filtered,r,n)}}}return this._visibleCache.visible}_unreadEmails(){let e=this.snapshot;return e&&e.unread_emails.count>0&&!Er(this._hidden,Ee,e)?e.unread_emails:null}_ignoredSenders(){let e=this.snapshot;if(!e?.ignored_senders.length)return[];let r=this._hidden;return r.size?e.ignored_senders.filter(n=>!Er(r,Ot(n.domain),e)):e.ignored_senders}_listed(e){if(e===Ee)return(this.snapshot?.unread_emails.count??0)>0;if(this.snapshot?.ignored_senders.some(n=>Ot(n.domain)===e))return!0;let r=this._lists();return r?[...r.review,...r.suggestions,...r.filtered].some(n=>n.id===e):!1}willUpdate(e){super.willUpdate(e);let r=this.shadowRoot?.activeElement,n=r instanceof HTMLElement?r.closest("[data-item-id]"):null;if(n){let a=[...this.renderRoot.querySelectorAll("[data-item-id]")].filter(o=>!o.closest("[hidden]"));this._focusedItem={id:n.dataset.itemId??"",index:a.indexOf(n)}}else this._focusedItem=null;this._hidden=So(this._hidden,this.snapshot),this._confirmClearAll&&!this._visibleLists()?.filtered.length&&(this._confirmClearAll=!1,r instanceof HTMLElement&&r.closest(".confirm")&&this._focusAfterUpdate("#panel-filtered"));let s=this._lists();if(s){let a=new Set([...s.review,...s.suggestions,...s.filtered].map(o=>o.id));this._listed(Ee)&&a.add(Ee);for(let o of this.snapshot?.ignored_senders??[])a.add(Ot(o.domain));this._editing!==null&&!a.has(this._editing)&&(this._editing=null,this._editProblem=null);for(let o of this._itemErrors.keys())a.has(o)||(this._itemErrors=si(this._itemErrors,o))}this._staying&&this.snapshot?.merge_suggestions.length&&(this._staying=!1),this._settleDecision(),this._startsHandOff()&&(this._handingOff=!0,this._handOffPending=!0)}updated(e){super.updated(e),this._syncVisibility(),this._handOffPending&&(this._handOffPending=!1,this._handOff());let r=this._focusedItem;this._focusedItem=null;let n=this._boxFollowUp;if(n&&!this._listed(n.suggestionId)&&(this._boxFollowUp=null),!r||this.shadowRoot?.activeElement||!tt())return;let s=this._shownTab(),o=[...this.renderRoot.querySelector(`#panel-${s}`)?.querySelectorAll("[data-item-id]")??[]];(To(o,r,n?.boxId??null)??this.renderRoot.querySelector(`#tab-${s}, #panel-${s}`))?.focus()}render(){if(!this._visible())return d;let e=this._visibleLists(),r=ze(this._config.title,i.defaultReviewTitle);return l`<ha-card>
      ${r?l`<div class="header"><h2 class="title">${r}</h2></div>`:d}
      ${this.renderBanners()}
      ${e?this._renderLists(e):l`<div class="content">${this.renderLoading()}</div>`}
      ${this._admin()?this._renderOwnerTools():d}
    </ha-card>${this.renderTestEmailDialog()}`}_renderOwnerTools(){return l`<div class="owner-tools">
      <button
        type="button"
        class="btn"
        data-test-file
        aria-describedby="test-file-hint"
        aria-haspopup="dialog"
        @click=${this._pickFile}
      >
        <ha-icon icon="mdi:email-search-outline" aria-hidden="true"></ha-icon>${i.testFile}
      </button>
      <input
        type="file"
        accept=".eml,message/rfc822"
        hidden
        data-eml-file
        @change=${this._onEmlFile}
      />
      <p class="hint" id="test-file-hint">${i.testFileHint}</p>
    </div>`}_pickFile(){this.renderRoot.querySelector("input[data-eml-file]")?.click()}_onEmlFile(e){let r=e.currentTarget,n=r.files?.[0];if(r.value="",!n)return;let s=this.renderRoot.querySelector("[data-test-file]");this.testEmailDialog()?.openFile(n,this.returnFocusTo(s))}_testEmail(e,r){let n=r.currentTarget;this.testEmailDialog()?.open(e,this.returnFocusTo(n))}_renderTestButton(e){return this._admin()?l`<button
      type="button"
      class="btn"
      data-test-email
      aria-haspopup="dialog"
      @click=${r=>this._testEmail(e,r)}
    >
      ${i.testEmail}
    </button>`:d}_renderLists(e){let r=this._renderReviewList(e.review,e.suggestions);return this._admin()?l`${this._renderTabs(e.review.length+e.suggestions.length+(this._unreadEmails()?1:0),e.filtered.length)}
      <div
        class="panel"
        role="tabpanel"
        id="panel-review"
        aria-labelledby="tab-review"
        tabindex="0"
        ?hidden=${this._tab!=="review"}
      >
        ${r}
      </div>
      <div
        class="panel"
        role="tabpanel"
        id="panel-filtered"
        aria-labelledby="tab-filtered"
        tabindex="0"
        ?hidden=${this._tab!=="filtered"}
      >
        ${this._renderFilteredList(e.filtered)}
      </div>`:l`<div
        class="panel"
        role="region"
        id="panel-review"
        aria-label=${i.tabReview}
        tabindex="0"
      >
        ${r}
      </div>`}_renderTabs(e,r){let n=s=>u(i.tabCount,{label:s==="review"?i.tabReview:i.tabFiltered,count:s==="review"?e:r});return l`<div
      class="tabs"
      role="tablist"
      aria-label=${i.reviewTabs}
      @keydown=${this._onTabKeyDown}
    >
      ${gt.map(s=>{let a=this._tab===s;return l`<button
          type="button"
          class="tab"
          role="tab"
          id="tab-${s}"
          data-tab=${s}
          aria-selected=${a?"true":"false"}
          aria-controls="panel-${s}"
          tabindex=${a?"0":"-1"}
          @click=${this._onTabClick}
        >
          ${n(s)}
        </button>`})}
    </div>`}_renderReviewList(e,r){let n=this.snapshot?.settings,s=n?Ro(n.ai_queue,n.ai_queue_seconds):null,a=s?l`<p class="hint queue-hint">${s}</p>`:d,o=this._renderStatus("review"),c=this._unreadEmails();return!e.length&&!r.length&&!c?l`${o}${a}<p class="empty">${i.emptyReview}</p>`:l`${o}${a}<div class="items">
      ${c?this._renderUnreadEmails(c):d}
      ${q(r,p=>p.id,(p,h)=>this._renderMergeSuggestion(p,h))}
      ${q(e,p=>p.id,(p,h)=>this._renderReviewItem(p,h))}
    </div>`}_renderUnreadEmails(e){let r=this._busyItems.has(Ee)?"true":"false",n=e.newest?N(e.newest,this.locale):"";return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${Ee}
      aria-labelledby="unread-emails-title"
      aria-busy=${r}
    >
      <h3 class="subject" id="unread-emails-title">${Po(e)}</h3>
      ${n?l`<p class="meta">
            ${u(e.count===1?i.receivedOn:i.unreadNewest,{date:n})}
          </p>`:d}
      <p class="hint">${i.unreadHint}</p>
      ${this._renderError(Ee)}
      <div class="row-actions">
        <button
          type="button"
          class="btn primary"
          title=${i.unreadRetryHint}
          aria-disabled=${r}
          @click=${this._retryUnread}
        >
          ${i.retry}
        </button>
        <button
          type="button"
          class="btn"
          title=${i.unreadDismissHint}
          aria-disabled=${r}
          @click=${this._dismissUnread}
        >
          ${i.dismiss}
        </button>
      </div>
    </article>`}_renderMergeSuggestion(e,r){let n=this.locale,a=this._busyItems.has(e.id)?"true":"false",o=`suggestion-subject-${r}`,c=Et(e.parcel,n),p=As(e.reason,e.parcel),h=e.reason==="box_more",g=this.snapshot?.settings,m=g?[...e.candidates].sort(yn(e.parcel,{today:g.today,timeZone:g.time_zone})):e.candidates;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      data-box-more=${h?e.parcel.id:d}
      aria-labelledby=${o}
      aria-busy=${a}
    >
      <div class="item-head">
        <span class="badge warning">${i.possibleDuplicate}</span>
      </div>
      <h3 class="subject" id=${o}>
        ${h?i.boxMoreTitle:u(i.suggestionTitle,{parcel:pt(e.parcel,n).title})}
      </h3>
      <p class="subject-lines">${this._renderLines(e.parcel)}</p>
      ${p?l`<p class="meta">${u(i.reasonIs,{reason:p})}</p>`:d}
      <p class="hint">${h?i.boxMoreHint:i.suggestionHint}</p>
      <ul class="candidates">
        ${m.map(f=>{let _=Et(f,n);return l`<li class="candidate">
            <span class="grow"
              >${this._renderLines(f)}${pr(e.parcel,f)?l`<span class="meta block" data-makes-private>${i.mergeMakesPrivate}</span>`:d}</span
            >
            <button
              type="button"
              class="btn"
              aria-label=${u(i.mergeSuggestedLabel,{candidate:_,title:c})}
              aria-disabled=${a}
              @click=${()=>this._decide(e,"suggestion/accept",{suggestion_id:e.id,parcel_id:f.id},k=>({parcels:wu(k,[f.id,e.parcel.id]),message:i.reviewDoneMerged}),Qs(e)&&m.length>1)}
            >
              ${i.mergeSuggested}
            </button>
          </li>`})}
      </ul>
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-label=${u(h?i.boxDoneLabel:i.keepApartLabel,{title:c})}
          aria-disabled=${a}
          @click=${()=>this._decide(e,"suggestion/dismiss",{suggestion_id:e.id},()=>({parcels:[e.parcel.id],message:i.reviewDoneKeptApart}))}
        >
          ${h?i.done:i.keepApart}
        </button>
      </div>
    </article>`}_renderLines(e){let r=pt(e,this.locale),n=Rt(e,this.locale);return l`<span class="block"><strong>${r.title}</strong> · ${r.when}</span>
      <span class="meta block">${r.carrier}</span>
      ${n?l`<span class="meta block">${n}</span>`:d}
      ${r.emails?l`<span class="meta block">${r.emails}</span>`:d}
      <span class="meta block items-line">${r.items??r.noItems}</span>`}_renderStatus(e){let r=this._status?.tab===e?this._status:null;return l`<div class="action-status" role="status">
      ${r?l`<div class="alert">
            <ha-icon icon=${r.icon} aria-hidden="true"></ha-icon>
            <span class="grow">${r.text}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:d}
    </div>`}_renderFilteredList(e){return l`${this._renderStatus("filtered")}
      <p class="hint filtered-hint">${i.filteredHint}</p>
      ${e.length?l`${this._renderClearAll()}
            <div class="items">
            ${q(e,r=>r.id,(r,n)=>this._renderFilteredItem(r,n))}
          </div>`:l`<p class="empty">${i.emptyFiltered}</p>`}
      ${this._renderIgnoredSenders()}`}_renderIgnoredSenders(){let e=this._ignoredSenders();return e.length?l`<section class="ignored" aria-labelledby="ignored-senders-title">
      <h3 class="section-label" id="ignored-senders-title">${i.ignoredSenders}</h3>
      <p class="hint">${i.ignoredSendersHint}</p>
      <ul class="candidates">
        ${q(e,r=>r.domain,r=>{let n=Ot(r.domain),s=this._busyItems.has(n)?"true":"false";return l`<li
              class="ignored-sender"
              tabindex="-1"
              data-item-id=${n}
              aria-busy=${s}
            >
              <div class="candidate">
                <span class="grow">${r.domain}</span>
                <button
                  type="button"
                  class="btn"
                  aria-label=${u(i.stopIgnoringLabel,{domain:r.domain})}
                  aria-disabled=${s}
                  @click=${()=>{this._unignore(r.domain)}}
                >
                  ${i.stopIgnoring}
                </button>
              </div>
              ${this._renderError(n)}
            </li>`})}
      </ul>
    </section>`:d}_renderClearAll(){return this._confirmClearAll?l`<div
      class="confirm"
      role="group"
      aria-labelledby="clear-all-question"
      @keydown=${this._onConfirmKeyDown}
    >
      <p id="clear-all-question">${i.clearAllQuestion}</p>
      <div class="row-actions">
        <button type="button" class="btn danger primary" @click=${this._clearAll}>
          ${i.clearAll}
        </button>
        <button type="button" class="btn" id="clear-all-cancel" @click=${this._cancelClearAll}>
          ${i.cancel}
        </button>
      </div>
    </div>`:l`<div class="row-actions clear-all">
        <button type="button" class="btn" id="clear-all" @click=${this._askClearAll}>
          ${i.clearAll}
        </button>
      </div>`}_renderHead(e,r,n=d){let s=Lo({subject:e.subject,removed:e.removed===!0});return l`<div class="item-head">
        <span class="sender">${e.sender||e.sender_domain}</span>${n}
      </div>
      <h3 class="subject" id=${r}>${s}</h3>`}_renderError(e){let r=this._itemErrors.get(e);return r?l`<div class="alert error" role="alert">
          <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${r}</span>
        </div>`:d}_renderReviewItem(e,r){let n=this.locale,s=this._busyItems.has(e.id),a=this._editing===e.id,o=`review-subject-${r}`,c=e.received??e.created,p=St(e.reason),h=[c?u(i.receivedOn,{date:N(c,n)}):"",e.mailbox_owner?u(i.mailboxOf,{owner:e.mailbox_owner}):"",p?u(i.reasonIs,{reason:p}):""].filter(Boolean),g=e.source==="ai"?l`<span class="badge ai" title=${i.aiSuggestionLabel}>
            ${i.aiBadge}<span class="sr-only">, ${i.aiSuggestionLabel}</span>
          </span>`:d;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${o}
      aria-busy=${s?"true":"false"}
    >
      ${this._renderHead(e,o,g)}
      ${h.length?l`<p class="meta">${h.join(" \xB7 ")}</p>`:d}
      ${e.authenticated?d:l`<div class="alert warning">
            <ha-icon icon="mdi:shield-alert-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              <strong class="block">${i.unverifiedSender}</strong>
              ${e.trusted_sender?u(i.trustedSenderNote,{domain:Ur(e)}):i.unverifiedSenderHint}
            </span>
          </div>`}
      ${e.reason===Jo?this._renderPaymentRequest(e):d}
      ${e.reason===bu?l`<p class="hint" data-order-news>${i.orderNewsHint}</p>`:d}
      ${e.checks?this._renderChecks(e.checks):d}
      ${e.errors.length?this._renderFailedChecks(e.errors):d}
      ${e.notes.length?this._renderNotes(e.notes):d}
      ${a?this._renderEditForm(e,s):this._renderSuggestion(e.suggestion)}
      ${this._renderError(e.id)} ${a?d:this._renderReviewActions(e,s)}
    </article>`}_renderPaymentRequest(e){let r=e.suggestion?$({carrier:e.suggestion.carrier,carrier_name:null}):null;return l`<div class="alert warning" data-payment-request>
      <ha-icon icon="mdi:shield-alert-outline" aria-hidden="true"></ha-icon>
      <span class="grow">
        <strong class="block">${i.paymentRequest}</strong>
        ${r?u(i.paymentRequestHint,{carrier:r}):i.paymentRequestHintAny}
      </span>
    </div>`}_renderChecks(e){return l`<details class="checks">
      <summary>${i.senderChecks}</summary>
      <dl class="facts">
        ${Co(e).map(([r,n])=>l`<dt>${r}</dt><dd>${n}</dd>`)}
      </dl>
    </details>`}_renderFailedChecks(e){return l`<details class="checks">
      <summary>${i.failedChecks}</summary>
      <ul class="codes">
        ${e.map(r=>{let n=ar(r);return l`<li><code>${r}</code>${n?`: ${n}`:d}</li>`})}
      </ul>
    </details>`}_renderNotes(e){return l`<details class="checks">
      <summary>${i.aiNotes}</summary>
      <p class="hint">${i.aiNotesHint}</p>
      <ul class="codes">
        ${e.map(r=>{let n=sr(r);return l`<li><code>${r}</code>${n?`: ${n}`:d}</li>`})}
      </ul>
    </details>`}_renderSuggestion(e){if(!e)return l`<p class="hint section-label">${i.noSuggestion}</p>`;let r=this.locale,n=I(e),s=[[i.fieldKind,Ne(e.kind)||null],[i.fieldMerchant,e.merchant],[i.fieldCarrier,$({carrier:e.carrier,carrier_name:null})],[i.fieldTrackingNumbers,e.tracking_numbers.join(", ")||null],[i.fieldOrderNumbers,e.order_numbers.join(", ")||null],[i.fieldReference,e.reference],[e.kind==="customer_return"?i.pickup:i.expected,n?P(n.start,n.end,r,yu):null],[i.timeWindow,j(e.window_start,e.window_end,r)],[i.pickupPoint,e.pickup_point],[i.pickupCode,e.pickup_code],[i.items,e.items.length?l`<ul>
              ${e.items.map(a=>l`<li>${a}</li>`)}
            </ul>`:null]];return l`<p class="section-label">${i.suggestion}</p>
      <dl class="facts">
        ${s.filter(([,a])=>a!==null&&a!=="").map(([a,o])=>l`<dt>${a}</dt><dd>${o}</dd>`)}
      </dl>`}_renderReviewActions(e,r){let n=r?"true":"false",s=Ur(e),a=gu(e),o=e.reason===Jo,c=e.known_sender?i.dismissKnownHint:e.free_mail?i.dismissFreeMailHint:null,p=`dismiss-hint-${e.id}`;return l`<div class="row-actions">
      ${a?l`<button
            type="button"
            class=${o?"btn":"btn primary"}
            aria-disabled=${n}
            @click=${()=>this._accept(e)}
          >
            ${i.accept}
          </button>`:d}
      <button
        type="button"
        class=${a||o?"btn":"btn primary"}
        data-edit
        aria-disabled=${n}
        @click=${()=>this._startEdit(e)}
      >
        ${i.edit}
      </button>
      <button
        type="button"
        class=${o?"btn primary":"btn"}
        aria-describedby=${c?p:d}
        aria-disabled=${n}
        @click=${()=>this._command(e.id,"review/dismiss",{review_id:e.id})}
      >
        ${i.dismiss}
      </button>
      ${e.trusted_sender||e.fill||c?d:l`<button
            type="button"
            class="btn"
            data-trust
            title=${u(i.trustSenderHint,{domain:s})}
            aria-disabled=${n}
            aria-expanded=${e.authenticated?d:this._confirmTrust===e.id?"true":"false"}
            @click=${()=>this._askTrust(e)}
          >
            ${i.trustSender}
          </button>`}
      ${c?d:l`<button
            type="button"
            class="btn danger"
            data-ignore
            title=${u(i.ignoreSenderHint,{domain:s})}
            aria-disabled=${n}
            aria-expanded=${this._confirmIgnore===e.id?"true":"false"}
            @click=${()=>this._askIgnore(e)}
          >
            ${i.ignoreSender}
          </button>`}
      ${this._renderTestButton({review_id:e.id})}
    </div>
    ${c?l`<p class="hint" id=${p}>${u(c,{domain:s})}</p>`:d}
    ${this._confirmTrust===e.id?this._renderTrustConfirm(e,s,r):d}
    ${this._confirmIgnore===e.id?this._renderIgnoreConfirm(e,s,r):d}`}_renderIgnoreConfirm(e,r,n){let s=`ignore-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${s}
      @keydown=${a=>this._onIgnoreKeyDown(a,e.id)}
    >
      <p id=${s}>${u(i.ignoreQuestion,{domain:r})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${n?"true":"false"}
          @click=${()=>this._ignore(e)}
        >
          ${u(i.ignoreConfirm,{domain:r})}
        </button>
        <button
          type="button"
          class="btn"
          data-ignore-cancel
          @click=${()=>this._cancelIgnore(e.id)}
        >
          ${i.cancel}
        </button>
      </div>
    </div>`}_renderTrustConfirm(e,r,n){let s=`trust-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${s}
      @keydown=${a=>this._onTrustKeyDown(a,e.id)}
    >
      <p id=${s}>${u(i.trustQuestion,{domain:r})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${n?"true":"false"}
          @click=${()=>{this._trust(e)}}
        >
          ${u(i.trustConfirm,{domain:r})}
        </button>
        <button type="button" class="btn" data-trust-cancel @click=${()=>this._cancelTrust(e.id)}>
          ${i.cancel}
        </button>
      </div>
    </div>`}_renderEditForm(e,r){let n=this._editForm,s=this._editProblem,a=Object.keys(Gt).filter(h=>!_u.has(h)||h===n.kind);a.includes(n.kind)||a.unshift(n.kind);let o=Kt();n.carrier&&!Object.hasOwn(Se,n.carrier)&&o.unshift({id:n.carrier,name:n.carrier});let c=(h,g,m="text")=>{let f=s?.field===h;return l`<label class="field">
        <span class="field-label">${g}</span>
        <input
          type=${m}
          name=${h}
          autocomplete="off"
          .value=${z(n[h])}
          aria-invalid=${f?"true":"false"}
          aria-describedby=${f?"edit-error":d}
          @input=${this._onEditInput}
        />
      </label>`},p=(h,g,m)=>l`<label class="field">
      <span class="field-label">${g}</span>
      <textarea
        name=${h}
        rows="2"
        autocomplete="off"
        spellcheck="false"
        .value=${z(n[h])}
        aria-describedby=${m}
        @input=${this._onEditInput}
      ></textarea>
    </label>`;return l`<form id="edit-form" class="edit-form" novalidate @submit=${this._submitEdit}>
      <div class="form-grid">
        <label class="field">
          <span class="field-label">${i.fieldKind}</span>
          <select name="kind" data-first @change=${this._onEditInput}>
            ${a.map(h=>l`<option value=${h} ?selected=${h===n.kind}>
                  ${Ne(h)||h}
                </option>`)}
          </select>
        </label>
        ${c("merchant",i.fieldMerchant)}
        <label class="field">
          <span class="field-label">${i.fieldCarrier}</span>
          <select name="carrier" @change=${this._onEditInput}>
            <option value="" ?selected=${n.carrier===""}>${i.carrierUnknown}</option>
            ${o.map(h=>l`<option value=${h.id} ?selected=${h.id===n.carrier}>
                  ${h.name}
                </option>`)}
          </select>
        </label>
        <div class="field">
          ${p("tracking_numbers",i.fieldTrackingNumbers,"edit-hint-tracking")}
          <p class="hint" id="edit-hint-tracking">${i.hintList}</p>
        </div>
        <div class="field">
          ${p("order_numbers",i.fieldOrderNumbers,"edit-hint-orders")}
          <p class="hint" id="edit-hint-orders">${i.hintList}</p>
        </div>
        ${c("reference",i.fieldReference)}
        ${c("eta_start",i.fieldEtaStart,"date")}
        ${c("eta_end",i.fieldEtaEnd,"date")}
        ${c("window_start",i.fieldWindowStart,"time")}
        ${c("window_end",i.fieldWindowEnd,"time")}
        ${c("pickup_point",i.fieldPickupPoint)}
        ${c("pickup_code",i.fieldPickupCode)}
        <label class="field wide">
          <span class="field-label">${i.fieldItems}</span>
          <textarea
            name="items"
            rows="3"
            .value=${z(n.items)}
            aria-describedby="edit-hint-items"
            @input=${this._onEditInput}
          ></textarea>
          <span class="hint" id="edit-hint-items">${i.hintItems}</span>
        </label>
      </div>
      ${s?l`<div class="alert error" id="edit-error" role="alert">
            <span class="grow">${s.message}</span>
          </div>`:d}
      <div class="row-actions">
        <button type="submit" class="btn primary" aria-disabled=${r?"true":"false"}>
          ${i.acceptWithChanges}
        </button>
        <button type="button" class="btn" @click=${()=>this._cancelEdit(e.id)}>
          ${i.cancel}
        </button>
      </div>
    </form>`}_renderFilteredItem(e,r){let n=`filtered-subject-${r}`,s=e.received??e.created,a=this._busyItems.has(e.id);return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${n}
      aria-busy=${a?"true":"false"}
    >
      ${this._renderHead(e,n)}
      ${s?l`<p class="meta">
            ${u(i.receivedOn,{date:N(s,this.locale)})}
          </p>`:d}
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-disabled=${a?"true":"false"}
          @click=${()=>this._command(e.id,"review/restore",{filtered_id:e.id})}
        >
          ${i.restore}
        </button>
        <button
          type="button"
          class="btn"
          title=${i.clearHint}
          aria-disabled=${a?"true":"false"}
          @click=${()=>this._command(e.id,"filtered/clear",{filtered_id:e.id})}
        >
          ${i.clear}
        </button>
        ${this._renderTestButton({filtered_id:e.id})}
      </div>
    </article>`}_selectTab(e,r){this._tab=e,r&&this.updateComplete.then(()=>this.renderRoot.querySelector(`#tab-${e}`)?.focus())}_onTabClick(e){let r=e.currentTarget.dataset.tab;this._selectTab(r,!1)}_onTabKeyDown(e){let r=gt.indexOf(this._tab),n=getComputedStyle(e.currentTarget).direction==="rtl",s;switch(e.key){case"ArrowRight":s=r+(n?-1:1);break;case"ArrowLeft":s=r+(n?1:-1);break;case"Home":s=0;break;case"End":s=gt.length-1;break;default:return}e.preventDefault();let a=gt[(s+gt.length)%gt.length];a&&this._selectTab(a,!0)}_focusAfterUpdate(e){this.updateComplete.then(()=>this.renderRoot.querySelector(e)?.focus())}_askClearAll(){this._confirmClearAll=!0,this._focusAfterUpdate("#clear-all-cancel")}_cancelClearAll(){this._confirmClearAll=!1,this._focusAfterUpdate("#clear-all")}_onConfirmKeyDown(e){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelClearAll())}async _clearAll(){let e=this.hass,r=this._visibleLists()?.filtered.map(n=>n.id)??[];if(!(!e||this._clearingAll||!r.length)){this._clearingAll=!0,this._confirmClearAll=!1,this._hidden=qn(this._hidden,r),this._focusAfterUpdate("#panel-filtered");try{await A(e,"filtered/clear_all"),this._hidden=Gn(this._hidden,r,this.snapshot,n=>this._listed(n))}catch(n){this._hidden=Kn(this._hidden,r),this.showActionError(u(i.actionFailed,{message:H(n)}))}finally{this._clearingAll=!1}}}_focusedItemId(){return this.shadowRoot?.activeElement?.closest("[data-item-id]")?.dataset.itemId??null}_focusHandedOn(){let e=this.shadowRoot?.activeElement;return e?e.matches("[data-item-id]"):tt()}_focusInItem(e,r){this.updateComplete.then(()=>{let n=this.renderRoot.querySelector(`[data-item-id="${CSS.escape(e)}"]`);(n?.querySelector(r)??n)?.focus()})}_startEdit(e){this._busyItems.has(e.id)||(this._editing=e.id,this._editForm=nn(e.suggestion),this._editProblem=null,this._itemErrors=si(this._itemErrors,e.id),this._focusInItem(e.id,"[data-first]"))}_cancelEdit(e){this._editing=null,this._editProblem=null,this._focusInItem(e,"[data-edit]")}_onEditInput(e){let r=e.currentTarget,n=r.name;this._editForm={...this._editForm,[n]:r.value},this._editProblem=null}_submitEdit(e){e.preventDefault();let r=this._editing;if(r===null||this._busyItems.has(r))return;let n=Zt(this._editForm);if(n){this._editProblem=n,this._focusInItem(r,`[name="${n.field}"]`);return}this._command(r,"review/accept",{review_id:r,overrides:us(this._editForm)},{onSuccess:()=>{this._editing===r&&(this._editing=null)}})}_accept(e){this._command(e.id,"review/accept",{review_id:e.id})}_askTrust(e){if(!this._busyItems.has(e.id)){if(this._confirmIgnore=null,e.authenticated){this._trust(e);return}this._confirmTrust=e.id,this._focusInItem(e.id,"[data-trust-cancel]")}}_cancelTrust(e){this._confirmTrust=null,this._focusInItem(e,"[data-trust]")}_onTrustKeyDown(e,r){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelTrust(r))}async _trust(e){let r=Ur(e);this._confirmTrust=null,this._status=null,this._focusInItem(e.id,"[data-trust]"),await this._command(e.id,"review/trust_sender",{review_id:e.id},{hide:!1,onSuccess:n=>{let s=n??{};this._status={icon:"mdi:shield-check-outline",text:Eo({domain:s.domain??r,added:s.added??0,rechecking:s.rechecking??0,kept:s.kept??0}),tab:"review"}}})}_askIgnore(e){this._busyItems.has(e.id)||(this._confirmTrust=null,this._confirmIgnore=e.id,this._focusInItem(e.id,"[data-ignore-cancel]"))}_cancelIgnore(e){this._confirmIgnore=null,this._focusInItem(e,"[data-ignore]")}_onIgnoreKeyDown(e,r){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelIgnore(r))}_ignore(e){let r=Ur(e);this._confirmIgnore=null,this._status=null,this._command(e.id,"review/ignore_sender",{review_id:e.id},{onSuccess:n=>{let s=n??{};this._status={icon:"mdi:email-off-outline",text:u(i.ignoreDone,{domain:typeof s.domain=="string"&&s.domain?s.domain:r}),tab:"review"}}})}async _unignore(e){let r=Ot(e);this._status=null,await this._command(r,"sender/unignore",{domain:e},{onSuccess:n=>{this._status={icon:"mdi:email-check-outline",text:u(i.unignoreDone,{domain:ro(n).domain||e}),tab:"filtered"}}})}async _retryUnread(){this._status=null,await this._command(Ee,"mail/retry_failed",{},{hide:!1,onSuccess:e=>{this._status={icon:"mdi:email-sync-outline",text:Ao(to(e)),tab:"review"}}})}async _dismissUnread(){await this._command(Ee,"mail/dismiss_failed",{})}_dismissStatus(){this._status=null,this.keepFocus(()=>this.messageFocusTarget())}messageFocusTarget(){return this.renderRoot.querySelector(`#panel-${this._shownTab()}`)}_decide(e,r,n,s,a=!1){if(!this.hass||this._busyItems.has(e.id)||this._hidden.has(e.id))return;this._admin()||(this._status=null),this._boxFollowUp=a?{boxId:e.parcel.id,suggestionId:e.id}:null;let o=null,c=this._command(e.id,r,n,{hide:!a,onSuccess:p=>{o=s(p)}}).then(()=>o);this._decision={suggestionId:e.id,done:c}}_settleDecision(){let e=this._decision;e&&this._hasContent()&&!this.snapshot?.merge_suggestions.some(r=>r.id===e.suggestionId)&&(this._decision=null)}_startsHandOff(){return!this._handingOff&&!this._staying&&!this.hidden&&!this._hasContent()&&!!(this.shadowRoot?.activeElement||this._decision!==null&&tt())}async _handOff(){let e=this._decision,r=e?await e.done:null;if(this._decision===e&&(this._decision=null),await new Promise(s=>setTimeout(s,0)),!this.isConnected||this._hasContent()||!this.shadowRoot?.activeElement&&!tt()){this._handingOff=!1;return}let n=r?.message??i.reviewDoneNothing;No({parcels:r?.parcels??[],message:n})||(r&&(this._status={icon:"mdi:check",text:r.message,tab:"review"}),this._staying=!0,this.keepFocus(()=>this.messageFocusTarget())),this._handingOff=!1}async _command(e,r,n,{hide:s=!0,onSuccess:a}={}){let o=this.hass;if(!o||this._busyItems.has(e)||this._hidden.has(e))return;let c=this._focusedItemId()===e;this._busyItems=new Set([...this._busyItems,e]),this._itemErrors=si(this._itemErrors,e),s&&(this._hidden=qn(this._hidden,[e]));try{let p=await A(o,r,n);s&&(this._hidden=Gn(this._hidden,[e],this.snapshot,h=>this._listed(h))),a?.(p)}catch(p){this._hidden=Kn(this._hidden,[e]);let h=u(i.actionFailed,{message:H(p)});this._listed(e)?(this._itemErrors=new Map([...this._itemErrors,[e,h]]),c&&s&&this._focusHandedOn()&&this._focusInItem(e,"[data-edit]")):this.showActionError(h)}finally{let p=new Set(this._busyItems);p.delete(e),this._busyItems=p}}};L("parcels-review-card",ai);Le("parcels-review-card",i.reviewCardName,i.reviewCardDescription);
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
lit-html/directive.js:
lit-html/directives/repeat.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/directive-helpers.js:
lit-html/directives/live.js:
  (**
   * @license
   * Copyright 2020 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/directives/style-map.js:
lit-html/directives/class-map.js:
  (**
   * @license
   * Copyright 2018 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
