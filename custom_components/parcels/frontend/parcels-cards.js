var bt=globalThis,vt=bt.ShadowRoot&&(bt.ShadyCSS===void 0||bt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,fn=Symbol(),gr=new WeakMap,rt=class{constructor(e,n,r){if(this._$cssResult$=!0,r!==fn)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=n}get styleSheet(){let e=this.o,n=this.t;if(vt&&e===void 0){let r=n!==void 0&&n.length===1;r&&(e=gr.get(n)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),r&&gr.set(n,e))}return e}toString(){return this.cssText}},_r=t=>new rt(typeof t=="string"?t:t+"",void 0,fn),R=(t,...e)=>{let n=t.length===1?t[0]:e.reduce((r,s,o)=>r+(a=>{if(a._$cssResult$===!0)return a.cssText;if(typeof a=="number")return a;throw Error("Value passed to 'css' function must be a 'css' function result: "+a+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(s)+t[o+1],t[0]);return new rt(n,t,fn)},br=(t,e)=>{if(vt)t.adoptedStyleSheets=e.map(n=>n instanceof CSSStyleSheet?n:n.styleSheet);else for(let n of e){let r=document.createElement("style"),s=bt.litNonce;s!==void 0&&r.setAttribute("nonce",s),r.textContent=n.cssText,t.appendChild(r)}},gn=vt?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let n="";for(let r of e.cssRules)n+=r.cssText;return _r(n)})(t):t;var{is:To,defineProperty:Ro,getOwnPropertyDescriptor:Ao,getOwnPropertyNames:Eo,getOwnPropertySymbols:Co,getPrototypeOf:Po}=Object,yt=globalThis,vr=yt.trustedTypes,Lo=vr?vr.emptyScript:"",Io=yt.reactiveElementPolyfillSupport,it=(t,e)=>t,_n={toAttribute(t,e){switch(e){case Boolean:t=t?Lo:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let n=t;switch(e){case Boolean:n=t!==null;break;case Number:n=t===null?null:Number(t);break;case Object:case Array:try{n=JSON.parse(t)}catch{n=null}}return n}},wr=(t,e)=>!To(t,e),yr={attribute:!0,type:String,converter:_n,reflect:!1,useDefault:!1,hasChanged:wr};Symbol.metadata??=Symbol("metadata"),yt.litPropertyMetadata??=new WeakMap;var ue=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,n=yr){if(n.state&&(n.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((n=Object.create(n)).wrapped=!0),this.elementProperties.set(e,n),!n.noAccessor){let r=Symbol(),s=this.getPropertyDescriptor(e,r,n);s!==void 0&&Ro(this.prototype,e,s)}}static getPropertyDescriptor(e,n,r){let{get:s,set:o}=Ao(this.prototype,e)??{get(){return this[n]},set(a){this[n]=a}};return{get:s,set(a){let d=s?.call(this);o?.call(this,a),this.requestUpdate(e,d,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??yr}static _$Ei(){if(this.hasOwnProperty(it("elementProperties")))return;let e=Po(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(it("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(it("properties"))){let n=this.properties,r=[...Eo(n),...Co(n)];for(let s of r)this.createProperty(s,n[s])}let e=this[Symbol.metadata];if(e!==null){let n=litPropertyMetadata.get(e);if(n!==void 0)for(let[r,s]of n)this.elementProperties.set(r,s)}this._$Eh=new Map;for(let[n,r]of this.elementProperties){let s=this._$Eu(n,r);s!==void 0&&this._$Eh.set(s,n)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let n=[];if(Array.isArray(e)){let r=new Set(e.flat(1/0).reverse());for(let s of r)n.unshift(gn(s))}else e!==void 0&&n.push(gn(e));return n}static _$Eu(e,n){let r=n.attribute;return r===!1?void 0:typeof r=="string"?r:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,n=this.constructor.elementProperties;for(let r of n.keys())this.hasOwnProperty(r)&&(e.set(r,this[r]),delete this[r]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return br(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,n,r){this._$AK(e,r)}_$ET(e,n){let r=this.constructor.elementProperties.get(e),s=this.constructor._$Eu(e,r);if(s!==void 0&&r.reflect===!0){let o=(r.converter?.toAttribute!==void 0?r.converter:_n).toAttribute(n,r.type);this._$Em=e,o==null?this.removeAttribute(s):this.setAttribute(s,o),this._$Em=null}}_$AK(e,n){let r=this.constructor,s=r._$Eh.get(e);if(s!==void 0&&this._$Em!==s){let o=r.getPropertyOptions(s),a=typeof o.converter=="function"?{fromAttribute:o.converter}:o.converter?.fromAttribute!==void 0?o.converter:_n;this._$Em=s;let d=a.fromAttribute(n,o.type);this[s]=d??this._$Ej?.get(s)??d,this._$Em=null}}requestUpdate(e,n,r,s=!1,o){if(e!==void 0){let a=this.constructor;if(s===!1&&(o=this[e]),r??=a.getPropertyOptions(e),!((r.hasChanged??wr)(o,n)||r.useDefault&&r.reflect&&o===this._$Ej?.get(e)&&!this.hasAttribute(a._$Eu(e,r))))return;this.C(e,n,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,n,{useDefault:r,reflect:s,wrapped:o},a){r&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,a??n??this[e]),o!==!0||a!==void 0)||(this._$AL.has(e)||(this.hasUpdated||r||(n=void 0),this._$AL.set(e,n)),s===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(n){Promise.reject(n)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[s,o]of this._$Ep)this[s]=o;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[s,o]of r){let{wrapped:a}=o,d=this[s];a!==!0||this._$AL.has(s)||d===void 0||this.C(s,void 0,o,d)}}let e=!1,n=this._$AL;try{e=this.shouldUpdate(n),e?(this.willUpdate(n),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(n)):this._$EM()}catch(r){throw e=!1,this._$EM(),r}e&&this._$AE(n)}willUpdate(e){}_$AE(e){this._$EO?.forEach(n=>n.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(n=>this._$ET(n,this[n])),this._$EM()}updated(e){}firstUpdated(e){}};ue.elementStyles=[],ue.shadowRootOptions={mode:"open"},ue[it("elementProperties")]=new Map,ue[it("finalized")]=new Map,Io?.({ReactiveElement:ue}),(yt.reactiveElementVersions??=[]).push("2.1.2");var vn=globalThis,kr=t=>t,wt=vn.trustedTypes,$r=wt?wt.createPolicy("lit-html",{createHTML:t=>t}):void 0,yn="$lit$",pe=`lit$${Math.random().toFixed(9).slice(2)}$`,wn="?"+pe,Oo=`<${wn}>`,Me=document,ot=()=>Me.createComment(""),at=t=>t===null||typeof t!="object"&&typeof t!="function",kn=Array.isArray,Er=t=>kn(t)||typeof t?.[Symbol.iterator]=="function",bn=`[ 	
\f\r]`,st=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,xr=/-->/g,Sr=/>/g,Ie=RegExp(`>|${bn}(?:([^\\s"'>=/]+)(${bn}*=${bn}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Tr=/'/g,Rr=/"/g,Cr=/^(?:script|style|textarea|title)$/i,$n=t=>(e,...n)=>({_$litType$:t,strings:e,values:n}),l=$n(1),nd=$n(2),rd=$n(3),L=Symbol.for("lit-noChange"),c=Symbol.for("lit-nothing"),Ar=new WeakMap,Oe=Me.createTreeWalker(Me,129);function Pr(t,e){if(!kn(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return $r!==void 0?$r.createHTML(e):e}var Lr=(t,e)=>{let n=t.length-1,r=[],s,o=e===2?"<svg>":e===3?"<math>":"",a=st;for(let d=0;d<n;d++){let u=t[d],h,g,m=-1,f=0;for(;f<u.length&&(a.lastIndex=f,g=a.exec(u),g!==null);)f=a.lastIndex,a===st?g[1]==="!--"?a=xr:g[1]!==void 0?a=Sr:g[2]!==void 0?(Cr.test(g[2])&&(s=RegExp("</"+g[2],"g")),a=Ie):g[3]!==void 0&&(a=Ie):a===Ie?g[0]===">"?(a=s??st,m=-1):g[1]===void 0?m=-2:(m=a.lastIndex-g[2].length,h=g[1],a=g[3]===void 0?Ie:g[3]==='"'?Rr:Tr):a===Rr||a===Tr?a=Ie:a===xr||a===Sr?a=st:(a=Ie,s=void 0);let _=a===Ie&&t[d+1].startsWith("/>")?" ":"";o+=a===st?u+Oo:m>=0?(r.push(h),u.slice(0,m)+yn+u.slice(m)+pe+_):u+pe+(m===-2?d:_)}return[Pr(t,o+(t[n]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),r]},lt=class t{constructor({strings:e,_$litType$:n},r){let s;this.parts=[];let o=0,a=0,d=e.length-1,u=this.parts,[h,g]=Lr(e,n);if(this.el=t.createElement(h,r),Oe.currentNode=this.el.content,n===2||n===3){let m=this.el.content.firstChild;m.replaceWith(...m.childNodes)}for(;(s=Oe.nextNode())!==null&&u.length<d;){if(s.nodeType===1){if(s.hasAttributes())for(let m of s.getAttributeNames())if(m.endsWith(yn)){let f=g[a++],_=s.getAttribute(m).split(pe),w=/([.?@])?(.*)/.exec(f);u.push({type:1,index:o,name:w[2],strings:_,ctor:w[1]==="."?$t:w[1]==="?"?xt:w[1]==="@"?St:De}),s.removeAttribute(m)}else m.startsWith(pe)&&(u.push({type:6,index:o}),s.removeAttribute(m));if(Cr.test(s.tagName)){let m=s.textContent.split(pe),f=m.length-1;if(f>0){s.textContent=wt?wt.emptyScript:"";for(let _=0;_<f;_++)s.append(m[_],ot()),Oe.nextNode(),u.push({type:2,index:++o});s.append(m[f],ot())}}}else if(s.nodeType===8)if(s.data===wn)u.push({type:2,index:o});else{let m=-1;for(;(m=s.data.indexOf(pe,m+1))!==-1;)u.push({type:7,index:o}),m+=pe.length-1}o++}}static createElement(e,n){let r=Me.createElement("template");return r.innerHTML=e,r}};function Ne(t,e,n=t,r){if(e===L)return e;let s=r!==void 0?n._$Co?.[r]:n._$Cl,o=at(e)?void 0:e._$litDirective$;return s?.constructor!==o&&(s?._$AO?.(!1),o===void 0?s=void 0:(s=new o(t),s._$AT(t,n,r)),r!==void 0?(n._$Co??=[])[r]=s:n._$Cl=s),s!==void 0&&(e=Ne(t,s._$AS(t,e.values),s,r)),e}var kt=class{constructor(e,n){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=n}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:n},parts:r}=this._$AD,s=(e?.creationScope??Me).importNode(n,!0);Oe.currentNode=s;let o=Oe.nextNode(),a=0,d=0,u=r[0];for(;u!==void 0;){if(a===u.index){let h;u.type===2?h=new We(o,o.nextSibling,this,e):u.type===1?h=new u.ctor(o,u.name,u.strings,this,e):u.type===6&&(h=new Tt(o,this,e)),this._$AV.push(h),u=r[++d]}a!==u?.index&&(o=Oe.nextNode(),a++)}return Oe.currentNode=Me,s}p(e){let n=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(e,r,n),n+=r.strings.length-2):r._$AI(e[n])),n++}},We=class t{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,n,r,s){this.type=2,this._$AH=c,this._$AN=void 0,this._$AA=e,this._$AB=n,this._$AM=r,this.options=s,this._$Cv=s?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,n=this._$AM;return n!==void 0&&e?.nodeType===11&&(e=n.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,n=this){e=Ne(this,e,n),at(e)?e===c||e==null||e===""?(this._$AH!==c&&this._$AR(),this._$AH=c):e!==this._$AH&&e!==L&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Er(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==c&&at(this._$AH)?this._$AA.nextSibling.data=e:this.T(Me.createTextNode(e)),this._$AH=e}$(e){let{values:n,_$litType$:r}=e,s=typeof r=="number"?this._$AC(e):(r.el===void 0&&(r.el=lt.createElement(Pr(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===s)this._$AH.p(n);else{let o=new kt(s,this),a=o.u(this.options);o.p(n),this.T(a),this._$AH=o}}_$AC(e){let n=Ar.get(e.strings);return n===void 0&&Ar.set(e.strings,n=new lt(e)),n}k(e){kn(this._$AH)||(this._$AH=[],this._$AR());let n=this._$AH,r,s=0;for(let o of e)s===n.length?n.push(r=new t(this.O(ot()),this.O(ot()),this,this.options)):r=n[s],r._$AI(o),s++;s<n.length&&(this._$AR(r&&r._$AB.nextSibling,s),n.length=s)}_$AR(e=this._$AA.nextSibling,n){for(this._$AP?.(!1,!0,n);e!==this._$AB;){let r=kr(e).nextSibling;kr(e).remove(),e=r}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},De=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,n,r,s,o){this.type=1,this._$AH=c,this._$AN=void 0,this.element=e,this.name=n,this._$AM=s,this.options=o,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=c}_$AI(e,n=this,r,s){let o=this.strings,a=!1;if(o===void 0)e=Ne(this,e,n,0),a=!at(e)||e!==this._$AH&&e!==L,a&&(this._$AH=e);else{let d=e,u,h;for(e=o[0],u=0;u<o.length-1;u++)h=Ne(this,d[r+u],n,u),h===L&&(h=this._$AH[u]),a||=!at(h)||h!==this._$AH[u],h===c?e=c:e!==c&&(e+=(h??"")+o[u+1]),this._$AH[u]=h}a&&!s&&this.j(e)}j(e){e===c?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},$t=class extends De{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===c?void 0:e}},xt=class extends De{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==c)}},St=class extends De{constructor(e,n,r,s,o){super(e,n,r,s,o),this.type=5}_$AI(e,n=this){if((e=Ne(this,e,n,0)??c)===L)return;let r=this._$AH,s=e===c&&r!==c||e.capture!==r.capture||e.once!==r.once||e.passive!==r.passive,o=e!==c&&(r===c||s);s&&this.element.removeEventListener(this.name,this,r),o&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},Tt=class{constructor(e,n,r){this.element=e,this.type=6,this._$AN=void 0,this._$AM=n,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(e){Ne(this,e)}},Ir={M:yn,P:pe,A:wn,C:1,L:Lr,R:kt,D:Er,V:Ne,I:We,H:De,N:xt,U:St,B:$t,F:Tt},Mo=vn.litHtmlPolyfillSupport;Mo?.(lt,We),(vn.litHtmlVersions??=[]).push("3.3.3");var Or=(t,e,n)=>{let r=n?.renderBefore??e,s=r._$litPart$;if(s===void 0){let o=n?.renderBefore??null;r._$litPart$=s=new We(e.insertBefore(ot(),o),o,void 0,n??{})}return s._$AI(t),s};var xn=globalThis,oe=class extends ue{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let n=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=Or(n,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return L}};oe._$litElement$=!0,oe.finalized=!0,xn.litElementHydrateSupport?.({LitElement:oe});var No=xn.litElementPolyfillSupport;No?.({LitElement:oe});(xn.litElementVersions??=[]).push("4.2.2");var Y={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},_e=t=>(...e)=>({_$litDirective$:t,values:e}),ae=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,n,r){this._$Ct=e,this._$AM=n,this._$Ci=r}_$AS(e,n){return this.update(e,n)}update(e,n){return this.render(...n)}};var{I:Do}=Ir,Mr=t=>t;var Dr=t=>t.strings===void 0,Nr=()=>document.createComment(""),je=(t,e,n)=>{let r=t._$AA.parentNode,s=e===void 0?t._$AB:e._$AA;if(n===void 0){let o=r.insertBefore(Nr(),s),a=r.insertBefore(Nr(),s);n=new Do(o,a,t,t.options)}else{let o=n._$AB.nextSibling,a=n._$AM,d=a!==t;if(d){let u;n._$AQ?.(t),n._$AM=t,n._$AP!==void 0&&(u=t._$AU)!==a._$AU&&n._$AP(u)}if(o!==s||d){let u=n._$AA;for(;u!==o;){let h=Mr(u).nextSibling;Mr(r).insertBefore(u,s),u=h}}}return n},be=(t,e,n=t)=>(t._$AI(e,n),t),Fo={},Rt=(t,e=Fo)=>t._$AH=e,Fr=t=>t._$AH,At=t=>{t._$AR(),t._$AA.remove()};var Hr=(t,e,n)=>{let r=new Map;for(let s=e;s<=n;s++)r.set(t[s],s);return r},B=_e(class extends ae{constructor(t){if(super(t),t.type!==Y.CHILD)throw Error("repeat() can only be used in text expressions")}dt(t,e,n){let r;n===void 0?n=e:e!==void 0&&(r=e);let s=[],o=[],a=0;for(let d of t)s[a]=r?r(d,a):a,o[a]=n(d,a),a++;return{values:o,keys:s}}render(t,e,n){return this.dt(t,e,n).values}update(t,[e,n,r]){let s=Fr(t),{values:o,keys:a}=this.dt(e,n,r);if(!Array.isArray(s))return this.ut=a,o;let d=this.ut??=[],u=[],h,g,m=0,f=s.length-1,_=0,w=o.length-1;for(;m<=f&&_<=w;)if(s[m]===null)m++;else if(s[f]===null)f--;else if(d[m]===a[_])u[_]=be(s[m],o[_]),m++,_++;else if(d[f]===a[w])u[w]=be(s[f],o[w]),f--,w--;else if(d[m]===a[w])u[w]=be(s[m],o[w]),je(t,u[w+1],s[m]),m++,w--;else if(d[f]===a[_])u[_]=be(s[f],o[_]),je(t,s[m],s[f]),f--,_++;else if(h===void 0&&(h=Hr(a,_,w),g=Hr(d,m,f)),h.has(d[m]))if(h.has(d[f])){let E=g.get(a[_]),x=E!==void 0?s[E]:null;if(x===null){let P=je(t,s[m]);be(P,o[_]),u[_]=P}else u[_]=be(x,o[_]),je(t,s[m],x),s[E]=null;_++}else At(s[f]),f--;else At(s[m]),m++;for(;_<=w;){let E=je(t,u[w+1]);be(E,o[_]),u[_++]=E}for(;m<=f;){let E=s[m++];E!==null&&At(E)}return this.ut=a,Rt(t,u),L}});var Ur="important",Ho=" !"+Ur,Z=_e(class extends ae{constructor(t){if(super(t),t.type!==Y.ATTRIBUTE||t.name!=="style"||t.strings?.length>2)throw Error("The `styleMap` directive must be used in the `style` attribute and must be the only part in the attribute.")}render(t){return Object.keys(t).reduce((e,n)=>{let r=t[n];return r==null?e:e+`${n=n.includes("-")?n:n.replace(/(?:^(webkit|moz|ms|o)|)(?=[A-Z])/g,"-$&").toLowerCase()}:${r};`},"")}update(t,[e]){let{style:n}=t.element;if(this.ft===void 0)return this.ft=new Set(Object.keys(e)),this.render(e);for(let r of this.ft)e[r]==null&&(this.ft.delete(r),r.includes("-")?n.removeProperty(r):n[r]=null);for(let r in e){let s=e[r];if(s!=null){this.ft.add(r);let o=typeof s=="string"&&s.endsWith(Ho);r.includes("-")||o?n.setProperty(r,o?s.slice(0,-11):s,o?Ur:""):n[r]=s}}return L}});var M=_e(class extends ae{constructor(t){if(super(t),t.type!==Y.PROPERTY&&t.type!==Y.ATTRIBUTE&&t.type!==Y.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!Dr(t))throw Error("`live` bindings can only contain a single expression")}render(t){return t}update(t,[e]){if(e===L||e===c)return e;let n=t.element,r=t.name;if(t.type===Y.PROPERTY){if(e===n[r])return L}else if(t.type===Y.BOOLEAN_ATTRIBUTE){if(!!e===n.hasAttribute(r))return L}else if(t.type===Y.ATTRIBUTE&&n.getAttribute(r)===e+"")return L;return Rt(t),e}});var Sn="parcels";function X(t,e,n){return t.callService(Sn,e,n,void 0,!1)}async function zr(t,e,n){let s=(await t.callService(Sn,e,n,void 0,!1,!0))?.response;if(typeof s!="object"||s===null)return null;let o=s.parcel_id;return typeof o=="string"&&o!==""?o:null}function j(t,e,n={}){return t.callWS({...n,type:`${Sn}/${e}`})}var he={amazon:"Amazon Logistics",asendia:"Asendia",bpost:"bpost",brt:"BRT",cainiao:"Cainiao",chronopost:"Chronopost",colissimo:"Colissimo",correos:"Correos",correos_express:"Correos Express",ctt:"CTT",ctt_expresso:"CTT Expresso",deutsche_post:"Deutsche Post",dhl:"DHL",dpd:"DPD",evri:"Evri",fedex:"FedEx",gls:"GLS",hermes:"Hermes",inpost:"InPost",la_poste:"La Poste",mondial_relay:"Mondial Relay",mrw:"MRW",nacex:"Nacex",paack:"Paack",postnl:"PostNL",poste_italiane:"Poste Italiane",royal_mail:"Royal Mail",sda:"SDA",seur:"SEUR",tnt:"TNT",ups:"UPS",usps:"USPS",vinted_go:"Vinted Go",yunexpress:"YunExpress",other:"Other"};function Et(){return Object.entries(he).filter(([t])=>t!=="other").map(([t,e])=>({id:t,name:e})).sort((t,e)=>t.name.localeCompare(e.name,"en",{sensitivity:"base"})).concat([{id:"other",name:he.other??"Other"}])}function Br(t){return Object.hasOwn(he,t)?he[t]??t:t}var i={weekCardName:"Parcels week",weekCardDescription:"A Monday to Sunday calendar of your parcel deliveries.",listCardName:"Parcels without a date",listCardDescription:"Active parcels that don't have a delivery date yet.",todayCardName:"Parcels today",todayCardDescription:"Today's deliveries and pickups, and the next delivery. Hides while there's nothing.",reviewCardName:"Parcels review",reviewCardDescription:"E-mails and possible duplicates that need a decision. Shown to administrators, and to others while one of their private parcels may be a duplicate.",defaultWeekTitle:"Parcels",defaultListTitle:"No date yet",defaultReviewTitle:"Parcels review",defaultTodayTitle:"Today",todayNothing:"Nothing today",todayNext:"Next",todayNextMore:"+{count} that day",todayHiddenNote:"Hidden on the dashboard while there's nothing today and nothing next.",tomorrow:"Tomorrow",loading:"Loading parcels\u2026",loadError:"Couldn't load parcels: {message}",refreshError:"Couldn't update parcels: {message}",unknownError:"Unknown error",close:"Close",cancel:"Cancel",save:"Save",dismissMessage:"Dismiss message",configInvalid:"Invalid configuration: expected a map of options.",configTitle:'Invalid configuration: "title" must be text.',configShowArchived:'Invalid configuration: "show_archived" must be true or false.',configPerson:'Invalid configuration: "person" must be a person, such as person.alex.',configHideWhenEmpty:'Invalid configuration: "hide_when_empty" must be true or false.',configAppearance:'Invalid configuration: "appearance" must be card or plain.',previousWeek:"Previous week",nextWeek:"Next week",today:"Today",goToToday:"Go to the current week",weekNavigation:"Week navigation",weekOf:"Week of {range}",refresh:"Check mailboxes now",refreshFailed:"Couldn't check the mailboxes: {message}",addParcel:"Add parcel",calendarFeed:"Deliveries in your phone's calendar",feedTitle:"Deliveries in your calendar",feedIntro:"Your phone's calendar can show the deliveries you see here: Apple Calendar, Google Calendar and Outlook subscribe to a private link, which Parcels keeps up to date.",feedWhat:"Each delivery shows its shop, carrier, status, time window and pickup point, never its tracking number or PIN. Someone else's private parcels aren't in it.",feedItemsOn:'Item names are included, as "Show item names on the lock screen and in calendars" is on in the Parcels options.',feedItemsOff:"Item names aren't included.",feedPrivacy:"Anyone with the link can see these deliveries without signing in, so keep it to yourself. You can make a new link or stop sharing here at any time.",feedLoading:"Loading your link\u2026",feedCreate:"Make a link",feedLink:"Your calendar link",feedCopy:"Copy link",feedCopied:"Copied. Paste it in your calendar app.",feedCopyFailed:"Couldn't copy automatically. The link is selected, so you can copy it yourself.",feedHowTitle:"Adding it to a calendar",feedHowApple:"iPhone and iPad: in Settings, Apps \u203A Calendar \u203A Calendar Accounts \u203A Add Account \u203A Other \u203A Add Subscribed Calendar, then paste the link. Mac: in Calendar, File \u203A New Calendar Subscription.",feedHowGoogle:"Google Calendar: on a computer, in Google Calendar, Other calendars \u203A + \u203A From URL, then paste the link. Google can take hours to show changes.",feedHowOutlook:"Outlook: Add calendar \u203A Subscribe from web, then paste the link.",feedReach:"Calendar apps fetch the link from Home Assistant, so your phone must reach this address. Google and Outlook fetch it from their servers, so for them it must be reachable from the internet.",feedNoUrl:"Home Assistant doesn't know its own address, so this is the one this browser uses. Set Home Assistant's URLs in Settings \u203A System \u203A Network.",feedReset:"New link",feedResetAsk:"Make a new link? The current one stops working: calendars that use it stop updating until you give them the new one.",feedResetDone:"New link made. The old one no longer works.",feedDelete:"Stop sharing",feedDeleteAsk:"Stop sharing? The link stops working, and calendars that use it stop updating. Remove the calendar from them too.",feedDeleteDone:"Sharing stopped. The link no longer works.",noDeliveriesThisWeek:"No deliveries this week",noDeliveriesThisDay:"No deliveries",filterLabel:"Show parcels",filterAll:"All",filterActive:"Active",filterRecent:"Recent",filterRecentHint:"Changed or expected this week",filterCompleted:"Completed",filterAttention:"Needs attention",filterAttentionHint:"Late, past their delivery window, without news for days, or delayed",filterEmptyWeek:"Nothing to show this week with this filter",filterNote:"Filter: {filter}",filterShowAll:"Show all",todayTag:"Today",lateGroup:"Late",lateExpected:"Late \xB7 expected {date}",lateSince:"Late \xB7 since {date}",lateExpectedLabel:"Late, expected {date}",lateSinceLabel:"Late since {date}",attentionOne:"1 needs attention",attentionMany:"{count} need attention",attentionLabel:"Show the parcels that need attention",attentionLaterOne:"1 more in a later week",attentionLater:"{count} more in later weeks",attentionLaterLabel:"Go to the first later week with a parcel that needs attention",windowMissed:"Window missed",windowMissedAt:"Window missed \xB7 {window}",windowMissedLabel:"Delivery window missed",windowMissedAtLabel:"Delivery window {window} missed",stuckOne:"No news for 1 working day",stuckDays:"No news for {count} working days",stuckNoDays:"No news for a while",delayed:"Delayed",noticeWindowMissed:"It was expected today, {window}, and isn't delivered yet.",noticeLate:"It was expected on {date} and isn't delivered yet.",noticeLateSince:"A delivery was missed or there was a problem on {date}, and it isn't delivered yet.",noticeStuck:"{stuck}: the last came {when}. The carrier's tracking may know more.",noticeStuckNoWhen:"{stuck}. The carrier's tracking may know more.",noticeDelayed:"The carrier said it's delayed ({when}).",noticeDelayedNoWhen:"The carrier said it's delayed.",estimated:"Estimated {date}",estimatedOn:"estimated {date}",estimateShopCarrier:"{count} earlier deliveries by {carrier} from this shop",estimateCarrier:"{count} earlier deliveries by {carrier}",estimateShop:"{count} earlier deliveries from this shop",estimateThisCarrier:"this carrier",estimateSameDay:"the same day",estimateOneDay:"1 working day",estimateDays:"{count} working days",estimateDayRange:"{low}\u2013{high} working days",estimateAfterShipping:"after shipping",estimateAfterOrder:"after the order",estimateReason:"From {deliveries}, which mostly took {days} {after}.",attentionReviewOne:"1 to review",attentionReview:"{count} to review",attentionReviewLabel:"Go to Needs review",reviewCardMissing:"Add the Parcels review card to this page to see what needs review.",privateParcel:"Private parcel",unnamedParcel:"Parcel",packages:"{count} packages",carrierNotKnown:"Carrier not known yet",carrierNotKnownLabel:"carrier not known yet",carrierIs:"carrier {carrier}",hasCode:"PIN in the details",pin:"PIN {code}",unknownSeller:"Unknown seller",itemsCount:"{count} items",itemsNotKnown:"Items not known yet",possibly:"Possibly: {items}",possiblyOr:" or ",itemsMore:"{name} +{count}",possibleMatches:"Possibly the same package as",possibleHintOrderMany:"Not confirmed: the carrier's e-mails for these deliveries don't name an order. Merge the one this package came in, or rule out the others.",possibleHintOrderOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge it if this package came in it, or rule it out.",possibleHintDeliveryMany:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order that came in it, or rule out the others.",possibleHintDeliveryOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order if it came in it, or rule it out.",possibleHintStemMany:"Not confirmed: this parcel's e-mails name only a shipment that several packages share. Merge the package they're about, or rule out the others.",possibleHintStemOne:"Not confirmed: this parcel's e-mails name only a shipment reference. Merge the package if they're about it, or rule it out.",possibleHintShipment:"Not confirmed: an e-mail names only the shipment this package is part of. Merge it if it's about this package, or rule it out.",possibleHintAmazonMany:"Not confirmed: Amazon's tracking fits these deliveries equally well. Merge the one this package came in, or rule out the others.",possibleHintAmazonOne:"Not confirmed: Amazon's tracking fits this delivery's times. Merge it if this package came in it, or rule it out.",possibleHintAmazonDeliveryMany:"Not confirmed: Amazon's tracking of these orders fits this delivery's times. Merge the ones that came in it, and rule out the rest.",possibleHintAmazonDeliveryOne:"Not confirmed: Amazon's tracking of this order fits this delivery's times. Merge the order if it came in it, or rule it out.",possibleHintSameOrderMany:"Not confirmed: these name the same order, which may come in more than one package. Merge the one about this package, or rule out the others.",possibleHintSameOrderOne:"Not confirmed: both name the same order, which may come in more than one package. Merge it if it's about the same package, or rule it out.",candidateEmail:"1 e-mail from {name}",candidateEmails:"{count} e-mails from {name}",candidateUpdate:"1 update from {name}",candidateUpdates:"{count} updates from {name}",candidateMore:"+{count} more",carrierEmailsNoItems:"Carrier e-mails don't list items",trackingNoItems:"Tracking updates don't list items",couldAlsoBe:"Could also be: {list}",couldAlsoBeOrder:"{items} (order {tail})",notThisOne:"Not this one",notThisOneLabel:"{candidate} isn't {title}",aiBadge:"AI",aiBadgeLabel:"found by the local AI",aiFilledLabel:"details filled in by the local AI",privateLabel:"private",autoMerged:"Auto-merged \u2014 check",autoMergedLabel:"merged automatically, please check",undo:"Undo",undoMergeLabel:"Undo the automatic merge of {title}",undoFailed:"Couldn't undo the merge: {message}",keep:"Keep",keepMergeLabel:"Keep the automatic merge of {title}",keepFailed:"Couldn't keep the merge: {message}",inferred:"Delivery inferred \u2014 check",inferredLabel:"delivery inferred, please check",undoInferredLabel:"Undo the inferred delivery of {title}",undoInferredFailed:"Couldn't undo the delivery: {message}",keepInferredLabel:"Keep the inferred delivery of {title}",keepInferredFailed:"Couldn't keep the delivery: {message}",handDeliveredNotice:"Marked delivered by hand. Undo if it hasn't arrived.",undoHandDeliveredLabel:"Undo marking {title} delivered",notMineNotice:"Archived as not for this home, with a notification's Not mine button. Undo brings it back.",undoNotMineLabel:"Undo archiving {title} as not mine",notMineLine:"Not for this home:",notMineOpenLabel:"{title}, not for this home",notMineOpenTitle:"Open its details, where Undo brings it back",awaitingNumber:"No tracking number from the shop",awaitingNumberLabel:"no tracking number from the shop",awaitingNumberNotice:"No tracking number from the shop. Find it on the shop's order page, then add it here.",awaitingNumberNoLinkNotice:"No tracking number from the shop. Find it in your account on the shop's website, then add it here.",openOrderPage:"Open order page",openOrderPageLabel:"Open the order page of {title}",addTrackingNumber:"Add tracking number",addTrackingNumberLabel:"Add a tracking number to {title}",addTrackingNumberHint:"Parcels finds the carrier from the number.",continuesBefore:"started before this week",continuesAfter:"continues after this week",deliveredOn:"delivered {date}",returnedOn:"returned {date}",expectedOn:"expected {date}",readyForPickupSince:"ready for pickup since {date}",statusOn:"{status} on {date}",windowFrom:"from {time}",windowUntil:"until {time}",noUndatedParcels:"Every active parcel has a delivery date.",noUndatedMatch:"No parcels without a date match this filter.",tabReview:"Needs review",tabFiltered:"Filtered",tabCount:"{label} ({count})",possibleDuplicate:"Possible duplicate",suggestionTitle:"Same parcel as {parcel}?",suggestionHint:"Merge the parcel that is the same one, or keep them apart.",reasonIs:"Reason: {reason}",mergeSuggested:"Merge",mergeSuggestedLabel:"Merge {candidate} into {title}",keepApart:"Keep apart",keepApartLabel:"Keep {title} apart from these parcels",reviewDoneMerged:"Merged. Nothing else to review.",reviewDoneKeptApart:"Kept apart. Nothing else to review.",reviewDoneNothing:"Nothing else to review.",reviewTabs:"Review lists",emptyReview:"Nothing to review.",emptyFiltered:"No filtered e-mails.",filteredHint:"E-mails the local AI classed as not about a parcel, and e-mails removed from a parcel in its details. Restore reads one again.",receivedOn:"Received {date}",noSubject:"(no subject)",mailboxOf:"Mailbox: {owner}",unverifiedSender:"Unverified sender",unverifiedSenderHint:"This e-mail didn't pass the sender checks (DKIM/DMARC). Make sure it's genuine before you accept it.",aiSuggestionLabel:"read by the local AI",suggestion:"Suggestion",noSuggestion:"No suggestion. Use Edit to enter the details yourself.",accept:"Accept",acceptWithChanges:"Accept with changes",edit:"Edit",dismiss:"Dismiss",trustSender:"Trust this sender",trustSenderHint:"Treat e-mails from {domain} as a known sender from now on",trustQuestion:"Trust {domain}? This e-mail failed the sender checks, and anyone can send e-mail that claims to come from {domain}. Its e-mails waiting here will be added as they are.",trustConfirm:"Trust {domain}",trustedSenderNote:"You trust {domain}, but this e-mail failed the sender checks. Make sure it's genuine before you accept it.",trustDone:"Trusted {domain}.",trustDoneWith:"Trusted {domain}: {parts}.",trustAddedOne:"added 1 e-mail",trustAddedMany:"added {count} e-mails",trustRecheckOne:"reading 1 e-mail again",trustRecheckMany:"reading {count} e-mails again",trustKeptOne:"1 still needs review",trustKeptMany:"{count} still need review",listAnd:"{list} and {last}",unreadOne:"Couldn't read 1 e-mail",unreadMany:"Couldn't read {count} e-mails",unreadFrom:"{unread}, from {senders}.",unreadOthers:"others",unreadUnknownOne:"an unknown sender",unreadUnknownMany:"unknown senders",unreadHint:"Parcels tried each one several times over a few days. Try again reads them now; Dismiss leaves them unread.",unreadNewest:"Newest received {date}",unreadRetryHint:"Read these e-mails again now",unreadDismissHint:"Leave these e-mails unread. Parcels won't try them again.",retryDoneWith:"Tried again: {parts}.",retryNothing:"No e-mails were waiting to be read again.",retryReadOne:"read 1 e-mail",retryReadMany:"read {count} e-mails",retryFailedOne:"1 still couldn't be read",retryFailedMany:"{count} still couldn't be read",retryGoneOne:"1 is no longer in the mailbox",retryGoneMany:"{count} are no longer in the mailbox",senderChecks:"Sender check details",failedChecks:"Checks the AI answer failed",aiNotes:"Notes on the AI answer",aiNotesHint:"What Parcels changed in the answer while checking it. These aren't failed checks.",checkHeaders:"Authentication headers",checkServers:"Servers, in order",checkNoServer:"(no name)",checkOriginals:"Renamed by the mail provider",checkUsed:"Header used",checkUsedNone:"None",checkUsedHeader:"Header {n}",checkNoResult:"none",ignoreSender:"Ignore this sender",ignoreSenderHint:"Skip e-mails from {domain} from now on",ignoreQuestion:"Ignore every e-mail from {domain}? Parcels stops reading its e-mails, including news about parcels already added, and removes its e-mails from Needs review and Filtered. You can stop ignoring it under Filtered.",ignoreConfirm:"Ignore {domain}",dismissKnownHint:"Remove only this e-mail. Parcels keeps reading the other e-mails from {domain}.",dismissFreeMailHint:"Remove only this e-mail. Anyone can send e-mail from {domain}, so Parcels can't trust or ignore it.",ignoredSenders:"Ignored senders",ignoredSendersHint:"Parcels doesn't read e-mails from these senders. Stop ignoring one to read its recent e-mails again.",stopIgnoring:"Stop ignoring",stopIgnoringLabel:"Stop ignoring {domain}",unignoreDone:"Stopped ignoring {domain}. Parcels reads its recent e-mails again.",ignoreDone:"Parcels now ignores {domain}. You can stop ignoring it under Filtered.",restore:"Restore",clear:"Clear",clearHint:"Remove this e-mail from the list. It won't be read again.",clearAll:"Clear all",clearAllQuestion:"Clear all filtered e-mails? They won't be read again.",aiQueueOne:"1 e-mail waiting for the local AI",aiQueueMany:"{count} e-mails waiting for the local AI",aiQueueMinutes:"{queue}, about {minutes} min",aiQueueHours:"{queue}, about {hours} h",fieldKind:"Type",fieldMerchant:"Merchant",fieldCarrier:"Carrier",fieldTrackingNumber:"Tracking number",fieldTrackingNumbers:"Tracking numbers",fieldOrderNumbers:"Order numbers",fieldReference:"Shipment reference",fieldEtaStart:"Expected from",fieldEtaEnd:"Expected until",fieldWindowStart:"Time window from",fieldWindowEnd:"Time window until",fieldPickupPoint:"Pickup point",fieldPickupCode:"PIN or pickup code",fieldItems:"Items",fieldPrivate:"Private (only the owners can see it)",fieldReturnReminder:"Remind everyone 2 days before the return window closes",fieldReportReminder:"Remind everyone before the last day to report a problem",returnBy:"Return by",reportBy:"Report a problem by",returnLastDay:"last day",returnOneDayLeft:"1 day left",returnDaysLeft:"{count} days left",returnTypicalHint:"Typical for this shop; its own terms decide.",reportTypicalHint:"The marketplace's time to report a problem with the item, from its delivery; its own terms decide.",hintList:"Separate with commas or new lines.",hintItems:"One per line.",carrierAuto:"Detect automatically",carrierUnknown:"Unknown",details:"Parcel details",status:"Status",sinceDate:"since {date}",reportedDate:"reported {date}",dateNotKnown:"Date not known",dateNotKnownInline:"date not known",dayTimeNotKnown:"{day}, time not known",carrier:"Delivered by",notKnownYet:"Not known yet",trackOnline:"Track on the carrier's site",manageDelivery:"Manage delivery",trackLive:"Track live",openOrder:"Open order",openOrders:"Open your orders",opensInNewTab:"(opens in a new tab)",trackingNumber:"Tracking number",copy:"Copy",copyTrackingNumber:"Copy the tracking number",copied:"Copied.",copyFailed:"Couldn't copy automatically. The number is selected, so you can copy it yourself.",merchant:"Merchant",seller:"Sold by",parcelAppName:"Name in the Parcel app",orders:"Orders",references:"Shipment reference",items:"Items",expected:"Expected",nextAttempt:"Next attempt",timeWindow:"Time window",pickupPoint:"Pickup point",collectBy:"Collect by",pickupCode:"PIN or pickup code",packagesInShipment:"Packages",showPackage:"Show package {name}",showParcel:"Show parcel {name}",parcelId:"Parcel ID",delivered:"Delivered",timeline:"Timeline",noTimeline:"No events yet.",provisional:"Provisional",provisionalHint:"Made from an order e-mail. It's completed when the shipping e-mail arrives.",archived:"Archived",private:"Private",loadingDetails:"Loading details\u2026",detailsError:"Couldn't load the details: {message}",retry:"Try again",notFound:"This parcel no longer exists.",aiNotice:"Found by the local AI. Check the details, then confirm them.",aiFilledNotice:"Some details were filled in by the local AI. Check them, then confirm.",confirm:"Confirm",confirmLabel:"Confirm the details the local AI found",confirmFilledLabel:"Confirm the details the local AI filled in",mergedNotice:"Merged automatically ({reason}). Check that it's one parcel.",mergedNoticeNoReason:"Merged automatically. Check that it's one parcel.",mergedNoticeItems:"Merged automatically ({reason}), though its e-mails list different items. Check that it's one parcel.",mergedNoticeNoReasonItems:"Merged automatically, though its e-mails list different items. Check that it's one parcel.",inferredNotice:"Probably delivered: another parcel from this shop was delivered around the expected day. Undo if it hasn't arrived.",inferredQuietNotice:"Probably delivered: no news for three weeks. Undo if it hasn't arrived.",inferredShipmentNotice:"Probably delivered: another package of this shipment was delivered. Undo if it hasn't arrived.",markDelivered:"Mark delivered",editDate:"Edit date",checkAgain:"Check again",checkingAgain:"Checking\u2026",checkAgainHint:"Read this parcel's e-mails again, and let the local AI look for what's missing",checkAgainReadOne:"Read 1 e-mail again.",checkAgainReadMany:"Read {count} e-mails again.",checkAgainGoneOne:"1 e-mail is no longer in the mailbox.",checkAgainGoneMany:"{count} e-mails are no longer in the mailbox.",checkAgainFailedOne:"1 e-mail couldn't be downloaded or read; try again later.",checkAgainFailedMany:"{count} e-mails couldn't be downloaded or read; try again later.",checkAgainNoEmails:"This parcel has no e-mails to read again.",checkAgainQueuedOne:"The local AI is checking 1 e-mail.",checkAgainQueuedMany:"The local AI is checking {count} e-mails.",checkAgainSuggest:"What it finds waits under Needs review.",checkAgainAuto:"What it finds is added to this parcel.",checkAgainNothingForAi:"There was nothing for the local AI to fill in.",checkAgainAiOff:"The local AI is off.",mergeWith:"Merge with\u2026",split:"Split\u2026",archive:"Archive",actions:"Actions",mergeIntro:"Choose the parcel to merge into this one. Likely matches come first.",mergeChoose:"Parcel",mergeConfirm:"Merge",mergeChooseFirst:"Choose a parcel first.",mergeSearch:"Search",mergeSearchPlaceholder:"Shop, item, order, number or carrier",mergeShowOlder:"Show older ({count})",mergeNoMatch:"No parcel matches the search.",noMergeCandidates:"There are no other parcels to merge with.",amazonTracking:"Amazon's tracking: delivered {when}",amazonTrackingAt:"Amazon's tracking: delivered {when} \xB7 {place}",amazonRulesOut:"Amazon's tracking rules this out: delivered at another time",amazonPointsElsewhere:"Amazon's tracking points to another package",numberTail:"No. {tail}",orderTail:"Order {tail}",splitIntro:"Choose what to move to a new parcel.",splitConfirm:"Split off",splitHint:"Choose at least one, but not all of them.",archiveQuestion:"Archive this parcel? It no longer counts as active.",dateEndBeforeStart:"The end date is before the start date.",dateEndWithoutStart:"Set a start date too.",windowEndBeforeStart:"The time window must end after it starts.",actionFailed:"That didn't work: {message}",dayAtTime:"{day} at {time}",originsTitle:"E-mails ({count})",originsAndUpdatesTitle:"E-mails and updates ({count})",originsHint:"What each e-mail and source said and added to this parcel, oldest first.",originEmail:"E-mail",originEdits:"Changed by hand",factShop:"Shop: {name}",factSeller:"Sold by {name}",factSentBy:"Sent by {name}",factShipment:"Shipment {n}/{total}",factCarrierNumber:"{carrier} No. {tail}",factReference:"Reference {tail}",factPickup:"Pickup: {place}",factName:"Name: {name}",originItems:"Items",originAiAll:"read by the local AI",originAiPart:"partly read by the local AI",originRepeats:"{count} more from {sender}",originRepeatsLatest:"latest: {said}",moveToNewParcel:"Move to a new parcel",moveToNewParcelLabel:"Move to a new parcel: {row}",removeFromParcels:"Remove from Parcels",removeFromParcelsLabel:"Remove from Parcels: {row}",splitBlockedNothingLeft:"Can't move: nothing else would be left in this parcel.",splitBlockedShared:"Can't move: it shares the tracking number or shipment with other e-mails here.",splitBlockedOther:"Can't move this one to a new parcel.",movedNotice:"Moved to a new parcel.",movedBackNotice:"Moved back into this parcel.",mergeUndoneNotice:"Merge undone.",removedNotice:"Removed from Parcels. It's listed under Filtered in Needs review.",removedGoneNotice:"Removed from Parcels. Nothing else was left in this parcel, so it's gone. Undo reads the e-mail again.",restoredNotice:"Restored. The e-mail was read again.",restoredElsewhereNotice:"Restored. The e-mail was read again into another parcel.",restoredReviewNotice:"Restored. The e-mail is no longer in the mailbox, so it waits under Needs review.",restoredNoParcelNotice:"Restored. The e-mail was read again, but it isn't part of a parcel now. Look under Needs review.",showOtherParcel:"Show",showOtherParcelLabel:"Show that parcel",removedFromParcel:"Removed from a parcel",addTitle:"Add parcel",addSubmit:"Add",trackingRequired:"Enter a tracking number.",trackingInvalid:"Enter a tracking number of 5 to 40 letters and digits, with at least one digit.",returnBadge:"Return",privateReturn:"Private return",returnTo:"Return to {merchant}",returnPlain:"Return",returnPickup:"Return pickup",returnPickedUp:"Return picked up",returnReceived:"Received by the shop",returnStarted:"Return started",pickupOn:"pickup {date}",pickedUpOn:"picked up {date}",returnStartedOn:"started {date}",receivedByShopLabel:"received by the shop",pickupRuleEmail:"date from the e-mail",pickupRuleNextWorkingDay:"the e-mail says the next working day",pickupRuleAssumed:"usually the working day after the e-mail",returnDetails:"Return details",pickup:"Pickup",returnStartedDay:"Started",returnCarrier:"Carrier",returnSentBackFrom:"Original delivery",returnEmails:"E-mails",returnId:"Return ID",returnNotFound:"This return no longer exists.",returnHint:"Items you send back to a shop. Their parcel keeps its delivery; the return shows on its pickup day.",returnPickedUpAt:"Picked up",markPickedUp:"Mark picked up",undoPickedUpLabel:"Undo marking the return to {title} picked up",removeReturn:"Remove",removeReturnQuestion:"Remove this return? Its e-mails won't be read again, and a delivery worked out only from it is undone.",inferredReturnNotice:"Probably delivered: you're sending its items back. Undo if it hasn't arrived."},Wr={ordered:"Ordered",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",exception:"Problem with delivery",ready_for_pickup:"Ready for pickup",returned:"Returned to sender",cancelled:"Cancelled"},jr={neighbour:"with a neighbour",mailbox:"in the mailbox",door:"at the door",reception:"at reception",garage:"in the garage",locker:"in a locker"},Ct={order:"Order confirmation",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",ready_for_pickup:"Ready for pickup",delayed:"Delayed",customs:"Held at customs",return:"Returned to sender",customer_return:"Return pickup",cancelled:"Cancelled",code:"Delivery code",not_parcel:"Not about a parcel",unknown:"Unknown"},Kr={parser:"E-mail",ai:"Local AI",manual:"Added by hand",seventeentrack:"17TRACK",parcelapp:"Parcel app",inferred:"Inferred from another delivery",inferred_return:"Inferred from a return",inferred_shipment:"Inferred from another package",quiet:"No news for three weeks",home:"Home Assistant"},Gr={doorbell:"Doorbell rang",camera:"Package seen",sensor:"Sensor triggered"},qr={unknown_sender:"Unknown sender",not_aligned:"The sender's domain isn't authenticated (DKIM/DMARC)",no_auth_header:"No authentication results in the e-mail",untrusted_authserv:"Authentication results from an unknown server",multiple_auth_results:"More than one set of authentication results, so it can't tell which is real",low_confidence:"Not sure about the details",unknown_format:"Unknown e-mail format",ai_suggestion:"Read by the local AI",ai_fill:"The local AI found details the parser missed",ai_unavailable:"The local AI wasn't available",ai_timeout:"The local AI took too long on this e-mail",ai_rejected:"The local AI's answer didn't pass the checks",restored:"Moved back from Filtered"},Vr={not_a_mapping:"The answer isn't a JSON object. Nothing in it is used.",kind_invalid:"The kind is missing, or isn't a kind Parcels knows. Nothing in the answer is used.",merchant_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',carrier_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',order_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_point_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_code_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_invalid:"The field is neither a list nor a text.",order_numbers_invalid:"The field is neither a list nor a text.",items_invalid:"The field is neither a list nor a text.",tracking_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",order_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",items_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",tracking_invalid:"A tracking number isn't text, isn't 4 to 40 letters and digits (spaces, dashes and dots aside), or fails its carrier's format or check digit.",tracking_not_in_email:"A tracking number isn't in the e-mail, nor a miscopy of exactly one number in it.",tracking_is_order:"A tracking number is the order number: the e-mail labels it so, or the AI also gave it as an order number and its format doesn't name its carrier.",tracking_is_pickup_code:"The e-mail writes a tracking number only as a delivery or pickup code.",tracking_is_other_number:"The e-mail labels a tracking number as a phone, tax or bank number.",order_invalid:"An order number isn't text, has more than 60 characters, or doesn't have 3 to 40 letters and digits, at least one of them a digit.",order_not_in_email:"An order number isn't in the e-mail, nor a miscopy of exactly one number in it.",order_is_part:"An order number is only part of longer, hyphen- or slash-joined numbers, and not exactly one of them can be an order number.",order_is_tracking:"A tracking number whose format names its carrier was also given as an order number, which the e-mail calls it.",order_is_pickup_code:"The e-mail writes an order number only as a delivery or pickup code.",pickup_code_invalid:"The pickup code isn't text, has more than 20 characters, or isn't 3 or more letters and digits, spaces and hyphens aside.",pickup_code_not_in_email:"The pickup code isn't in the e-mail.",pickup_code_is_number:"The pickup code equals a tracking or order number.",pickup_point_invalid:"The pickup point isn't plain text, or has more than 120 characters.",merchant_invalid:"The merchant isn't plain text, or has more than 60 characters.",item_invalid:"An item isn't plain text.",carrier_unknown:"The carrier isn't text, or isn't a carrier Parcels knows.",carrier_not_in_email:"The carrier didn't send the e-mail, and the e-mail neither names it nor has a number whose format identifies it as that carrier's.",eta_start_unparsed:"A date can't be read.",eta_end_unparsed:"A date can't be read.",eta_start_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_before_start:"The last delivery day is before the first.",eta_not_delivery_date:"The date overlaps no delivery date in the e-mail, and it had passed when the e-mail arrived or the e-mail gives it as another date: a deadline, or an order, shipping, offer or replaced date.",eta_not_in_text:"The e-mail has no date, weekday or span at all. A delivery today, in an out-for-delivery e-mail, is allowed.",eta_is_mail_day:"In an order or shipping e-mail, the date is the day the e-mail arrived, and no delivery phrase in its subject or text gives that day, nor a sentence saying the customer receives the parcel that day.",window_start_unparsed:"A time can't be read.",window_end_unparsed:"A time can't be read.",window_end_before_start:"The time window doesn't end after it starts.",window_without_date:"A time window comes without a date.",not_parcel_has_tracking:"The answer says the e-mail isn't about a parcel, but gives a tracking number, or the e-mail has one whose format identifies it."},Yr={tracking_added_by_detector:"Parcels' own detector added a tracking number that the e-mail writes.",pickup_code_from_text:"The e-mail's only delivery or pickup code was used, as the answer gave none that the e-mail writes.",item_recommended:"Products the e-mail lists only under Buy again or Recommended for you were dropped.",item_is_number:"An item that was the parcel's tracking or order number, code or reference was dropped.",item_is_carrier_label:"In a carrier's e-mail, an item that only names the sender, the carrier or the shipper was dropped, such as Envios Exemplo in your Envios Exemplo package.",item_placeholder:"A generic placeholder given as an item, such as Item 1, was dropped.",item_fragment:"Pieces of a promotion or a footer given as items, such as Recomende or e ganhe, were dropped.",kind_from_text:"The e-mail's words give a different status from the answer's, and theirs was used.",out_for_delivery_not_today:"Out for delivery, with a later delivery date and no such words in the e-mail, was read as in transit.",eta_dropped_for_kind:"A date was dropped, as no delivery is pending in e-mails of this kind.",eta_from_text:"The date by the e-mail's delivery words was used, as the answer gave another date or none.",order_moved_to_tracking:"An order number was the parcel's tracking number: in a carrier's e-mail, or given as both, as a number whose format names its carrier, while the e-mail doesn't call it an order.",order_from_text:"An order number was taken as the e-mail writes it: the whole joined number, or a miscopy repaired.",tracking_from_text:"A miscopied tracking number was replaced by the e-mail's own.",merchant_is_carrier:"The shop given was this e-mail's carrier, so it was dropped.",carrier_unproven:"The shop, such as Amazon, was given as the carrier without proof that it delivers, so the carrier was left empty.",merchant_from_sender_name:"A shop given as a domain was named from the sender's name.",merchant_from_text:"A shop given as a domain was named from a line of the e-mail.",pickup_point_not_pickup:"An address the e-mail doesn't give as a pickup point was dropped.",pickup_point_generic:"A generic pickup point, such as a branch, was dropped."},Qr={same_number:"same tracking number",same_merchant_eta:"same shop and delivery date",same_merchant_day:"same shop, delivered on the expected day",same_merchant_domain:"the shop's tracked shipment followed its order",same_order:"same order",same_reference:"same shipment reference",amazon_tracking:"Amazon's tracking matches the carrier's times",parcel_switch:"the Parcel app switched Amazon's tracking to the carrier's number",relay:"the shop relayed the carrier's news"};function p(t,e){return t.replace(/\{(\w+)\}/g,(n,r)=>Object.hasOwn(e,r)?String(e[r]):n)}var Uo=/^Validation error:\s*/;function Zr(t){return t.replace(Uo,"").trim()||t.trim()}function ne(t){if(typeof t=="string"&&t.trim())return Zr(t);if(t&&typeof t=="object"){let e=t.message;if(typeof e=="string"&&e.trim())return Zr(e);let n=t.code;if(typeof n=="string"&&n.trim())return n}return i.unknownError}var zo=["a[href]","button:not([disabled])","input:not([disabled]):not([type='hidden'])","select:not([disabled])","textarea:not([disabled])","[tabindex]:not([tabindex='-1'])"].join(",");function Bo(t){return[...t.querySelectorAll(zo)].filter(e=>!e.closest("[hidden], [inert]")&&e.getClientRects().length>0)}function Xr(t,e){if(t.key!=="Tab"||t.altKey||t.ctrlKey||t.metaKey)return;let n=Bo(e),r=n[0],s=n[n.length-1];if(!r||!s){t.preventDefault(),e.focus();return}let a=e.getRootNode().activeElement,d=a instanceof HTMLElement&&e.contains(a)&&a!==e;t.shiftKey&&(!d||a===r)?(t.preventDefault(),s.focus()):!t.shiftKey&&(!d||a===s)&&(t.preventDefault(),r.focus())}var Wo="parcels-error",Jr="parcels-open-parcel",ei="parcels-open-return",le=class extends oe{static properties={hass:{attribute:!1},_open:{state:!0},_busy:{state:!0},_error:{state:!0}};_returnFocus=null;_pressedBackdrop=!1;_hadFocus=!1;_session=0;constructor(){super(),this.hass=void 0,this._open=!1,this._busy=!1,this._error=null}render(){return l`<dialog
      aria-labelledby="dialog-title"
      @close=${this._onClose}
      @keydown=${this._onKeyDown}
      @pointerdown=${this._onPointerDown}
      @click=${this._onClick}
    >
      ${this._open?this.renderContent():c}
    </dialog>`}renderContent(){return c}canLightDismiss(){return!this._busy}dialogClosed(){}handleEscape(){return!1}get isOpen(){return this._open}async showDialog(e){this._session+=1,this._returnFocus=e,this._open=!0,this._busy=!1,this._error=null,await this.updateComplete;let n=this._dialog();!n||!this._open||!this.isConnected||(n.open||n.showModal(),this.focusInDialog("[data-autofocus]"))}closeDialog(){let e=this._dialog();e?.open&&e.close(),this._finishClose(!0)}focusInDialog(e){this.renderRoot.querySelector(`dialog ${e}`)?.focus()}async focusAfterRender(e){await this.updateComplete,this._open&&this.focusInDialog(e)}async runAction(e,n,r){if(this._busy)return;let s=this._session;this._busy=!0,this._error=null;try{await e(),this._open&&this._session===s&&n?.()}catch(o){let a=p(i.actionFailed,{message:ne(o)});this._open&&this._session===s?r?r(a):this._error=a:this.dispatchEvent(new CustomEvent(Wo,{detail:a}))}finally{this._session===s&&(this._busy=!1)}}disconnectedCallback(){super.disconnectedCallback(),this._finishClose(!1)}willUpdate(e){this._hadFocus=this._open&&!!this.shadowRoot?.activeElement}updated(e){this._hadFocus&&this._open&&!this.shadowRoot?.activeElement&&this.focusInDialog("[data-autofocus]"),this._hadFocus=!1}_dialog(){return this.renderRoot.querySelector("dialog")}_finishClose(e){if(!this._open)return;let n=this._returnFocus;this._returnFocus=null,this._open=!1,this._busy=!1,this._error=null,this._pressedBackdrop=!1,this.dialogClosed(),e&&n?.()}_onClose(e){let n=e.currentTarget;e.target===n&&!n.open&&this._finishClose(!0)}_onKeyDown(e){if(e.key==="Escape"&&this.handleEscape()){e.preventDefault(),e.stopPropagation();return}Xr(e,e.currentTarget)}_onPointerDown(e){this._pressedBackdrop=e.target===e.currentTarget}_onClick(e){let n=this._pressedBackdrop&&e.target===e.currentTarget;this._pressedBackdrop=!1,n&&this.canLightDismiss()&&this.closeDialog()}};var jo=/^(\d{4})-(\d{2})-(\d{2})$/,Ko=/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)(?:[.,](\d+))?(Z|[+-]\d{2}(?::?\d{2})?)?$/i,Go=[31,28,31,30,31,30,31,31,30,31,30,31];function qo(t){return t%4===0&&t%100!==0||t%400===0}function Vo(t,e){return e===2&&qo(t)?29:Go[e-1]??0}function It(t){if(typeof t!="string")return null;let e=jo.exec(t);if(!e)return null;let n=Number(e[1]),r=Number(e[2]),s=Number(e[3]);return r<1||r>12||s<1||s>Vo(n,r)?null:{year:n,month:r,day:s}}function K(t){return It(t)!==null}function Pt(t){let e=It(t);if(!e)throw new RangeError(`Not a YYYY-MM-DD date: ${t}`);return e}function Lt({year:t,month:e,day:n}){let r=e<=2?t-1:t,s=Math.floor(r/400),o=r-s*400,a=(e+9)%12,d=Math.floor((153*a+2)/5)+n-1,u=o*365+Math.floor(o/4)-Math.floor(o/100)+d;return s*146097+u-719468}function Yo(t){let e=t+719468,n=Math.floor(e/146097),r=e-n*146097,s=Math.floor((r-Math.floor(r/1460)+Math.floor(r/36524)-Math.floor(r/146096))/365),o=r-(365*s+Math.floor(s/4)-Math.floor(s/100)),a=Math.floor((5*o+2)/153),d=o-Math.floor((153*a+2)/5)+1,u=a<10?a+3:a-9;return{year:s+n*400+(u<=2?1:0),month:u,day:d}}function Qo({year:t,month:e,day:n}){return`${String(t).padStart(4,"0")}-${String(e).padStart(2,"0")}-${String(n).padStart(2,"0")}`}function J(t,e){return Qo(Yo(Lt(Pt(t))+e))}function G(t,e){return Lt(Pt(e))-Lt(Pt(t))}function Zo(t){return((Lt(Pt(t))+3)%7+7)%7}function me(t){return J(t,-Zo(t))}function ni(t){return Array.from({length:7},(e,n)=>J(t,n))}function v(t,e){return t<e?-1:t>e?1:0}function ri(t,e){return v(t,e)>=0?t:e}function N(t){if(typeof t!="string")return null;let e=Ko.exec(t.trim());if(!e)return null;let[,n,r,s,o]=e;if(!n||!r||!K(n))return null;let a=s?`.${s.slice(0,3).padEnd(3,"0")}`:"",d="Z";if(o&&o.toUpperCase()!=="Z"){let h=o.slice(1).replace(":","").padEnd(4,"0");d=`${o[0]}${h.slice(0,2)}:${h.slice(2,4)}`}let u=Date.parse(`${n}T${r}${a}${d}`);return Number.isNaN(u)?null:u}var ti=new Map;function Xo(t){let e=ti.get(t);if(!e){let n={calendar:"gregory",numberingSystem:"latn",year:"numeric",month:"2-digit",day:"2-digit"};try{e=new Intl.DateTimeFormat("en-US",{...n,timeZone:t})}catch{e=new Intl.DateTimeFormat("en-US",{...n,timeZone:"UTC"})}ti.set(t,e)}return e}function I(t,e){if(K(t))return t;let n=N(t);if(n===null)return null;let r="",s="",o="";for(let d of Xo(e).formatToParts(n))d.type==="year"?r=d.value:d.type==="month"?s=d.value:d.type==="day"&&(o=d.value);let a=`${r.padStart(4,"0")}-${s}-${o}`;return K(a)?a:null}function Jo(t){return[...new Set(t)]}function ii(t){return Jo(t.split(/[\n,;]+/).map(e=>e.trim()).filter(Boolean))}function ea(t){return t.split(/\r?\n/).map(e=>e.trim()).filter(Boolean)}var ta=/[\s\-.\u00ad\u200b-\u200d\u2010-\u2015\u2060\u2212\ufeff]/g,na=/^[0-9A-Za-z]{9}_\d{1,2}$/;function si(t){let e=t.replace(ta,"");return e?na.test(e)||/^[0-9A-Za-z]{5,40}$/.test(e)&&/\d/.test(e)?null:i.trackingInvalid:i.trackingRequired}function de(t){let e=/^(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?$/.exec((t??"").trim());if(!e)return null;let n=Number(e[1]),r=Number(e[2]);return n>23||r>59?null:`${String(n).padStart(2,"0")}:${String(r).padStart(2,"0")}`}function re(t){let e=t.trim();return e||null}function ra(t,e){return e&&!t?i.dateEndWithoutStart:t&&e&&v(e,t)<0?i.dateEndBeforeStart:null}function ia(t,e){let n=de(t),r=de(e);return n&&r&&r<=n?i.windowEndBeforeStart:null}function oi(t){return{eta_start:t.eta_start??"",eta_end:t.eta_end??"",window_start:de(t.window_start)??"",window_end:de(t.window_end)??""}}function Ot(t){let e=ra(t.eta_start,t.eta_end);if(e)return{message:e,field:e===i.dateEndWithoutStart?"eta_start":"eta_end"};let n=ia(t.window_start,t.window_end);return n?{message:n,field:"window_end"}:null}function ai(t,e){return{parcel_id:t,eta_start:re(e.eta_start),eta_end:re(e.eta_end),window_start:de(e.window_start),window_end:de(e.window_end)}}var li="shipped";function Tn(t){return{kind:t?.kind||li,merchant:t?.merchant??"",carrier:t?.carrier??"",tracking_numbers:(t?.tracking_numbers??[]).join(", "),order_numbers:(t?.order_numbers??[]).join(", "),eta_start:t?.eta_start??"",eta_end:t?.eta_end??"",window_start:de(t?.window_start)??"",window_end:de(t?.window_end)??"",pickup_point:t?.pickup_point??"",pickup_code:t?.pickup_code??"",items:(t?.items??[]).join(`
`),reference:t?.reference??""}}function di(t){return{kind:t.kind.trim()||li,merchant:re(t.merchant),carrier:re(t.carrier),tracking_numbers:ii(t.tracking_numbers),order_numbers:ii(t.order_numbers),eta_start:re(t.eta_start),eta_end:re(t.eta_end),window_start:de(t.window_start),window_end:de(t.window_end),pickup_point:re(t.pickup_point),pickup_code:re(t.pickup_code),items:ea(t.items),reference:re(t.reference)}}function ci(t){let e=t.tracking_number.trim();if(!e)return null;let n={tracking_number:e},r=re(t.carrier);r&&(n.carrier=r);let s=re(t.merchant);return s&&(n.merchant=s),t.private&&(n.private=!0),n}function Rn(t,e){return t.length>0&&t.length<e}var sa="https://github.com/fratei/ha-parcels";function D(t,e){customElements.get(t)||customElements.define(t,e)}function ve(t,e,n){let r=window;Array.isArray(r.customCards)||(r.customCards=[]);let s=r.customCards;s.some(o=>o?.type===t)||s.push({type:t,name:e,description:n,preview:!0,documentationURL:sa})}var F=R`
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
`,Ke=R`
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
`,Mt=R`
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
`,ye=R`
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
`;var ui={tracking_number:"",carrier:"",merchant:"",private:!1},An=class extends le{static properties={_form:{state:!0},_missingNumber:{state:!0}};static styles=[F,ye,R`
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
    `];constructor(){super(),this._form=ui,this._missingNumber=!1}async open(e=null){this._form=ui,this._missingNumber=!1,await this.showDialog(e)}canLightDismiss(){return!1}renderContent(){let e=this._form,n=this._missingNumber;return l`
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
              .value=${M(e.tracking_number)}
              aria-invalid=${n?"true":"false"}
              aria-describedby=${n?"tracking-error":c}
              @input=${this._onInput}
            />
          </label>
          ${n?l`<p class="field-error" id="tracking-error">${i.trackingRequired}</p>`:c}
          <label class="field">
            <span class="field-label">${i.fieldCarrier}</span>
            <select name="carrier" @change=${this._onInput}>
              <option value="" ?selected=${e.carrier===""}>${i.carrierAuto}</option>
              ${Et().map(r=>l`<option value=${r.id} ?selected=${e.carrier===r.id}>
                    ${r.name}
                  </option>`)}
            </select>
          </label>
          <label class="field">
            <span class="field-label">${i.fieldMerchant}</span>
            <input
              name="merchant"
              autocomplete="off"
              .value=${M(e.merchant)}
              @input=${this._onInput}
            />
          </label>
          <label class="check-row">
            <input
              type="checkbox"
              name="private"
              .checked=${M(e.private)}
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
          </div>`:c}
      <div class="dialog-actions">
        <button type="button" class="btn" @click=${this.closeDialog}>${i.cancel}</button>
        <button
          type="submit"
          form="add-form"
          class="btn primary"
          aria-disabled=${this._busy?"true":"false"}
        >
          ${i.addSubmit}
        </button>
      </div>
    `}_onInput(e){let n=e.currentTarget,r=n.name,s=n instanceof HTMLInputElement&&n.type==="checkbox"?n.checked:n.value;this._form={...this._form,[r]:s},r==="tracking_number"&&this._missingNumber&&n.value.trim()&&(this._missingNumber=!1)}_submit(e){e.preventDefault();let n=this.hass;if(!n||this._busy)return;let r=ci(this._form);if(!r){this._missingNumber=!0,this.focusAfterRender("#tracking-number");return}this.runAction(()=>X(n,"add",r),()=>this.closeDialog())}};D("parcels-add-dialog",An);function En(t){return typeof t=="string"&&t!==""?t:null}function oa(t){let e=typeof t=="object"&&t!==null?t:{},n=En(e.path),r=e.item_names===!0;return n?{path:n,url:En(e.url),created:En(e.created),item_names:r}:{path:null,url:null,created:null,item_names:r}}function aa(t,e){return t.path?t.url??`${e.replace(/\/+$/,"")}${t.path}`:null}var Cn=class extends le{static properties={_feed:{state:!0},_asking:{state:!0},_copyState:{state:!0},_status:{state:!0}};static styles=[F,ye,R`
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
    `];constructor(){super(),this._feed=null,this._asking=null,this._copyState="idle",this._status=""}async open(e=null){this._reset(),await this.showDialog(e),await this._command("calendar_feed","[data-autofocus]")}dialogClosed(){this._reset()}_reset(){this._feed=null,this._asking=null,this._copyState="idle",this._status=""}_command(e,n,r=""){let s=this.hass;if(!s)return Promise.resolve();let o=null;return this.runAction(async()=>{o=await j(s,e)},()=>{this._feed=oa(o),this._asking=null,this._copyState="idle",this._status=r,this.focusAfterRender(n)})}renderContent(){let e=this._feed;return l`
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
        ${e?this._renderItemNames(e):c}
        ${e===null?this._error?c:l`<p class="hint" role="status">${i.feedLoading}</p>`:e.path?this._renderLink(e):l`<p class="hint">${i.feedPrivacy}</p>`}
        <p class="hint done" role="status">${this._status}</p>
      </div>
      ${this._error?l`<div class="dialog-error">
              <div class="alert error" role="alert">
                <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
                <span class="grow">${this._error}</span>
              </div>
            </div>`:c}
      ${this._asking?this._renderAsking(this._asking):c}
      <div class="dialog-actions">${this._renderActions(e)}</div>
    `}_renderItemNames(e){return e.item_names?l`<div class="alert" data-item-names>
          <ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${i.feedItemsOn}</span>
        </div>`:l`<p class="hint" data-item-names>${i.feedItemsOff}</p>`}_renderLink(e){let n=typeof location>"u"?"":location.origin,r=aa(e,n)??"";return l`
      <label class="field-label link-label" for="feed-link">${i.feedLink}</label>
      <div class="copy-row">
        <input
          id="feed-link"
          readonly
          spellcheck="false"
          .value=${r}
          @focus=${s=>s.currentTarget.select()}
        />
        <button type="button" class="btn primary" data-copy data-autofocus @click=${this._copy}>
          <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.feedCopy}
        </button>
        <span class="copy-status hint" role="status">
          ${this._copyState==="copied"?i.feedCopied:this._copyState==="failed"?i.feedCopyFailed:""}
        </span>
      </div>
      ${e.url?c:l`<div class="alert warning">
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
    `}_renderAsking(e){let n=e==="reset";return l`<div class="dialog-status">
      <div class="alert warning" role="group" aria-labelledby="feed-ask">
        <span class="grow" id="feed-ask"
          >${n?i.feedResetAsk:i.feedDeleteAsk}</span
        >
        <button type="button" class="btn" data-ask-cancel @click=${this._cancelAsking}>
          ${i.cancel}
        </button>
        <button
          type="button"
          class=${n?"btn primary":"btn danger primary"}
          data-ask-confirm
          aria-disabled=${this._busy?"true":"false"}
          @click=${n?this._resetLink:this._deleteLink}
        >
          ${n?i.feedReset:i.feedDelete}
        </button>
      </div>
    </div>`}_renderActions(e){let n=this._busy?"true":"false";return e?.path?l`<button
          type="button"
          class="btn danger"
          data-ask="delete"
          aria-disabled=${n}
          @click=${()=>this._ask("delete")}
        >
          ${i.feedDelete}
        </button>
        <button
          type="button"
          class="btn"
          data-ask="reset"
          aria-disabled=${n}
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
              aria-disabled=${n}
              @click=${this._createLink}
            >
              ${i.feedCreate}
            </button>`:c}`}_ask(e){this._busy||(this._asking=e,this._status="",this.focusAfterRender("[data-ask-cancel]"))}handleEscape(){return this._asking===null?!1:(this._cancelAsking(),!0)}_cancelAsking(){let e=this._asking;this._asking=null,e&&this.focusAfterRender(`[data-ask="${e}"]`)}_createLink(){this._command("calendar_feed/create","[data-copy]")}_resetLink(){this._command("calendar_feed/reset","[data-copy]",i.feedResetDone)}_deleteLink(){this._command("calendar_feed/delete","[data-create]",i.feedDeleteDone)}async _copy(e){let n=e.currentTarget,r=this.renderRoot.querySelector("#feed-link"),s=r?.value;if(!s)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(s),this._copyState="copied";return}catch{}r.focus(),r.select();let o=!1;try{o=document.execCommand("copy")}catch{o=!1}this._copyState=o?"copied":"failed",o&&n.focus()}};D("parcels-feed-dialog",Cn);function la(t){try{return Intl.DateTimeFormat.supportedLocalesOf([t]),t}catch{return"en"}}function da(){let t=new Intl.DateTimeFormat(void 0,{hour:"numeric"}).resolvedOptions().hourCycle;return t==="h11"||t==="h12"}function Ge(t,e){let n=la(t?.locale?.language||t?.language||"en"),r=t?.locale?.time_format,s;r==="12"?s=!0:r==="24"?s=!1:r==="system"&&(s=da());let o=t?.locale?.time_zone==="local"?void 0:e||t?.config?.time_zone||void 0;return{language:n,hour12:s,timeZone:o}}var pi=new Map;function ce(t,e,n){let r=e.hour!==void 0||e.timeStyle!==void 0,s={...e,timeZone:n?"UTC":t.timeZone};r&&t.hour12!==void 0&&(s.hour12=t.hour12);let o=JSON.stringify([t.language,s]),a=pi.get(o);if(!a){try{a=new Intl.DateTimeFormat(t.language,s)}catch{a=new Intl.DateTimeFormat(t.language,{...s,timeZone:void 0})}pi.set(o,a)}return a}function Dt(t){let e=It(t);return e?new Date(Date.UTC(e.year,e.month-1,e.day)):null}var Ft={weekday:"short",day:"numeric",month:"short"},hi={day:"numeric",month:"short",year:"numeric"},we={dateStyle:"medium"};function T(t,e,n=Ft){let r=Dt(t);return r?ce(e,n,!0).format(r):t}var ca={weekday:"short",day:"numeric"},ua=/^en(?:-|$)/;function mi(t,e){let n=Dt(t);if(!n)return t;let r=ce(e,ca,!0);if(ua.test(r.resolvedOptions().locale)){let s=r.formatToParts(n),o=s.find(d=>d.type==="weekday")?.value,a=s.find(d=>d.type==="day")?.value;if(o&&a)return`${o} ${a}`}return r.format(n)}function C(t,e,n,r=Ft){let s=Dt(t),o=Dt(e);return!s||!o?[t,e].filter(Boolean).join(" \u2013 "):t===e?ce(n,r,!0).format(s):ce(n,r,!0).formatRange(s,o)}function Nt(t,e){let n=/^(\d{1,2}):(\d{2})/.exec(t);if(!n)return t;let r=new Date(Date.UTC(1970,0,1,Number(n[1]),Number(n[2])));return ce(e,{hour:"numeric",minute:"2-digit"},!0).format(r)}function q(t,e,n){return t&&e?`${Nt(t,n)}\u2013${Nt(e,n)}`:t?p(i.windowFrom,{time:Nt(t,n)}):e?p(i.windowUntil,{time:Nt(e,n)}):null}function H(t,e){if(!t)return"";let n=N(t);return n===null?t:ce(e,{dateStyle:"medium",timeStyle:"short"},!1).format(n)}var pa={hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"};function ha(t,e){return t%1e3!==0?!1:ce({language:"en-GB",hour12:void 0,timeZone:e},pa,!1).formatToParts(t).every(r=>r.type==="literal"||r.value==="00")}function ie(t,e){let n=t?N(t):null;if(n===null)return"";let r=ce(e,Ft,!1).format(n);return ha(n,e.timeZone)?r:p(i.dayAtTime,{day:r,time:ce(e,{timeStyle:"short"},!1).format(n)})}function Q(t,e,n=Ft){let r=t?N(t):null;return r===null?"":p(i.dayTimeNotKnown,{day:ce(e,n,!1).format(r)})}function ke(t){if(typeof t!="string")return null;let e=t.trim();return e||null}function fi(t){let e=t.trim();if(!/^[a-z0-9]+(?:[_-][a-z0-9]+)*$/.test(e))return e;let n=e.replace(/[_-]+/g," ");return n.charAt(0).toUpperCase()+n.slice(1)}function qe(t,e){let n=ke(e);return n?Object.hasOwn(t,n)?t[n]??n:fi(n):""}function A(t){let e=ke(t.carrier_name);if(e)return e;let n=ke(t.carrier);return!n||n==="other"?null:Object.hasOwn(he,n)?Br(n):fi(n)}function k(t){return t.restricted?i.privateParcel:ke(t.merchant)??ke(t.name)??A(t)??ke(t.tracking_number)??i.unnamedParcel}function gi(t){let e=ke(t.name);return e&&!t.restricted&&e!==k(t)?e:null}function _i(t){return t.eta_source==="parcelapp"?Fe(t.eta_source):null}function V(t){return qe(Wr,t)}function dt(t){return qe(Ct,t)}function Fe(t){return qe(Kr,t)}function bi(t){return qe(Gr,t)}function vi(t){switch(t.inferred_reason){case"quiet":return i.inferredQuietNotice;case"return":return i.inferredReturnNotice;case"shipment":return i.inferredShipmentNotice;default:return i.inferredNotice}}function yi(t){return qe(qr,t)}function Pn(t,e){let n=ke(e);return n&&Object.hasOwn(t,n)?t[n]??null:null}function wi(t){return Pn(Yr,t)}function ki(t){return Pn(Vr,t)}function $i(t){return Pn(jr,t)}function Ht(t){return qe(Qr,t)}var $e={weekday:"short",day:"numeric",month:"short",year:"numeric"};function xi(t,e){let n=V(t.status),r=t.status==="attempted"&&t.status_reported?i.reportedDate:i.sinceDate;if(t.status_undated){let s=t.status_timeless?Q(t.status_time,e,we):"";return`${n} \xB7 ${s?p(r,{date:s}):i.dateNotKnownInline}`}return t.status_time?`${n} \xB7 ${p(r,{date:H(t.status_time,e)})}`:n}function Si(t,e){let n;if(t.delivered_undated)n=t.delivered_timeless&&Q(t.delivered_at,e,we)||i.dateNotKnown;else if(t.delivered_at)n=H(t.delivered_at,e);else return null;let r=$i(t.left_at);return r?`${n} \xB7 ${r}`:n}function Ti(t,e,n){let r=t.next_attempt;return r&&r>=e?T(r,n,$e):null}function Ri(t,e){return t.collect_by?T(t.collect_by,e,$e):null}var Ai=["doorbell","camera","sensor"],Ei=["neighbour","mailbox","door","reception","garage","locker"],Ut=["window_missed","late","stuck","delayed"];function Ln(t,e){let n=[],r=new Map;for(let s of t){let o=e(s),a=o===null?void 0:r.get(o);if(a){a.push(s);continue}let d=[s];n.push(d),o!==null&&r.set(o,d)}return n}function In(t,...e){return t.restricted||t.shipment_group===null?null:JSON.stringify([t.shipment_group,t.status,...e])}function Ve(t,e){return t.id<e.id?-1:t.id>e.id?1:0}function zt(t){return Ln(t,e=>In(e)).map(e=>{let n=[...e].sort(Ve);return{parcel:e.reduce((r,s)=>Ve(s,r)<0?s:r),members:n}})}function ma(t){return t.reduce((e,n)=>n!==null&&(e===null||n<e)?n:e,null)}function fa(t){return t.reduce((e,n)=>n!==null&&(e===null||n>e)?n:e,null)}function ga(t){let e=s=>Ut.indexOf(s.reason),n=new Set,r=[];for(let s of t.flatMap(o=>o.attention).sort((o,a)=>e(o)-e(a)))n.has(s.reason)||(n.add(s.reason),r.push(s));return r}function Ci(t,e){return e.length<2?t:{...t,window_start:ma(e.map(n=>n.window_start)),window_end:fa(e.map(n=>n.window_end)),ai:e.some(n=>n.ai),ai_filled:e.some(n=>n.ai_filled),private:e.some(n=>n.private),has_code:e.some(n=>n.has_code),pickup_code:_a(e),items:ba(t,e),auto_merged:e.find(n=>n.auto_merged)?.auto_merged??null,inferred:e.some(n=>n.inferred),awaiting_number:e.some(n=>n.awaiting_number),attention:ga(e)}}function _a(t){let e=new Set;for(let n of t){let r=n.pickup_code?.trim();r&&e.add(r)}return e.size>0?[...e].join(", "):null}function ba(t,e){let n=[...t.items],r=new Set(n);for(let s of e)for(let o of s.items)r.has(o)||(r.add(o),n.push(o));return n}function Pi(t,e){let n=e.shipment_group;if(n===null||e.restricted)return[];let r=t.filter(s=>s.shipment_group===n&&!s.restricted).sort((s,o)=>(s.tracking_number??"").localeCompare(o.tracking_number??"","en",{numeric:!0})||Ve(s,o));return r.length>1?r:[]}var Bt="var(--secondary-text-color, #727272)",Li="var(--info-color, #039be5)",va="var(--warning-color, #ffa600)",ya="var(--success-color, #43a047)",Ii="var(--error-color, #db4437)",wa="var(--purple-color, #926bc7)",Oi={ordered:Bt,shipped:Li,in_transit:Li,out_for_delivery:va,delivered:ya,attempted:Ii,exception:Ii,ready_for_pickup:wa,returned:Bt,cancelled:Bt},Mi={ordered:"mdi:cart-outline",shipped:"mdi:truck-fast",in_transit:"mdi:truck-fast",out_for_delivery:"mdi:truck-delivery",delivered:"mdi:package-check",ready_for_pickup:"mdi:storefront",attempted:"mdi:alert-circle-outline",exception:"mdi:alert-circle-outline"};function Ni(t){return(Object.hasOwn(Mi,t)?Mi[t]:void 0)??"mdi:package-variant-closed"}function ct(t){return Object.hasOwn(Oi,t)?Oi[t]:Bt}var ka=new Set(["delivered","returned","cancelled"]);function He(t){return!ka.has(t)}function O(t){let e=K(t.eta_start)?t.eta_start:null,n=K(t.eta_end)?t.eta_end:null,r=e??n;return r?{start:r,end:n&&v(n,r)>=0?n:r}:null}function ee(t){return He(t.status)}function Wt(t,e){let n=N(t.status_time),r=N(e.status_time);return n!==r?n===null?1:r===null?-1:r-n:t.id<e.id?-1:t.id>e.id?1:0}function $a(t){return(t.status==="attempted"||t.status==="exception")&&N(t.status_time)!==null}function Ui(t){return t.filter(e=>ee(e)&&!e.archived&&O(e)===null&&!$a(e)).sort(Wt)}var xa=7,Sa=9999;function Di(t){return t.replace(/[^0-9a-z]/gi,"").toUpperCase()}function Fi(t){return t.merchant?.trim().toLowerCase()??""}function zi(t,e){let n=t.delivered_undated&&!t.delivered_timeless;return t.status!=="delivered"||t.inferred||n?null:I(t.delivered_at,e)}function Hi(t,e){let n=zi(t,e);if(n)return{start:n,end:n};let r=O(t);if(r)return r;let s=I(t.delivered_at??t.status_time,e);return s?{start:s,end:s}:null}function Bi(t,e,n){let r=(s,o)=>{let a=zi(s,n),d=I(o.shipped_at??o.ordered_at,n);return a!==null&&d!==null&&v(a,d)<0};return r(t,e)||r(e,t)}function On(t,e,n){let r=Hi(t,n),s=Hi(e,n);return!r||!s?Sa:v(r.end,s.start)<0?G(r.end,s.start):v(s.end,r.start)<0?G(s.end,r.start):0}function Mn(t,{timeZone:e}){let n=new Set(t.order_numbers.map(Di).filter(Boolean)),r=Fi(t),s=o=>o.order_numbers.some(a=>n.has(Di(a)))?0:r&&Fi(o)===r?1:2;return(o,a)=>s(o)-s(a)||+!ee(o)-+!ee(a)||On(t,o,e)-On(t,a,e)||Wt(o,a)}function Ta(t,{today:e,timeZone:n}){if(t.archived||t.status==="cancelled")return!0;if(ee(t))return!1;let r=I(t.delivered_at??t.status_time,n);return r!==null&&G(r,e)>xa}function Wi(t,e,n,r=new Set){let s=[],o=[];for(let d of t){if(d.id===e.id||d.restricted)continue;(Ta(d,n)||Bi(e,d,n.timeZone)?o:s).push(d)}s.sort(Mn(e,n)),o.sort(Wt);let a=(d,u)=>Number(r.has(d.id))-Number(r.has(u.id));return{likely:s.sort(a),older:o.sort(a)}}function ji(t,e,n){return e.has(t)?"ruled_out":n.has(t)?"elsewhere":null}function Ki(t,e){let n=e.toLowerCase().split(/\s+/).filter(Boolean);return n.length?t.filter(r=>{let s=[r.merchant,A(r),r.tracking_number,...r.order_numbers,...r.items].filter(Boolean).join(" ").toLowerCase();return n.every(o=>s.includes(o))}):[...t]}function Gi(t){let e=new Map;for(let n of t??[]){let r=e.get(n.parcel.id)??[];for(let s of n.candidates)r.some(o=>o.id===s.id)||r.push(s);e.set(n.parcel.id,r)}return e}function Nn(t,e){let n=[],r=new Set,s=(o,a,d)=>{r.has(a.id)||(r.add(a.id),n.push({suggestionId:o.id,parcel:a,candidateId:d,reason:o.reason}))};for(let o of t??[])if(o.parcel.id===e)for(let a of o.candidates)s(o,a,a.id);else o.candidates.some(a=>a.id===e)&&s(o,o.parcel,e);return n}function qi(t,e,{timeZone:n}){let r=s=>On(t,s.parcel,n);return e.filter(s=>!Bi(t,s.parcel,n)).sort((s,o)=>r(s)-r(o)||Wt(s.parcel,o.parcel))}function Vi(t,e,n){return Nn(t,e).map(r=>r.parcel).filter(r=>r.id!==n&&!r.archived&&!r.restricted&&r.status!=="cancelled"&&r.status!=="returned"&&(r.items.length>0||r.order_numbers.length>0))}function Ra(t){let e=t.length>1,n=t.some(r=>r.candidateId===r.parcel.id);return t.length&&t.every(r=>r.reason==="same_reference")?n?i.possibleHintShipment:e?i.possibleHintStemMany:i.possibleHintStemOne:t.length&&t.every(r=>r.reason==="amazon_tracking")?n?e?i.possibleHintAmazonDeliveryMany:i.possibleHintAmazonDeliveryOne:e?i.possibleHintAmazonMany:i.possibleHintAmazonOne:t.length&&t.every(r=>r.reason==="same_order")?e?i.possibleHintSameOrderMany:i.possibleHintSameOrderOne:n?e?i.possibleHintDeliveryMany:i.possibleHintDeliveryOne:e?i.possibleHintOrderMany:i.possibleHintOrderOne}var Aa=new Set(["same_reference","amazon_tracking","same_order"]);function Yi(t){let e=new Map;for(let n of t){let r=Aa.has(n.reason)?n.reason:"",s=e.get(r);s?s.push(n):e.set(r,[n])}return[...e.values()].map(n=>({hint:Ra(n),matches:n}))}function Zi(t,e,n){return e?.kind==="delivered"||e?.kind==="returned"||e?.kind==="late"?null:q(t.window_start,t.window_end,n)}var Xi={day:"numeric",month:"short"};function Ji(t,e){return t?.kind!=="late"||!t.expected?null:G(t.expected,t.from)<=6?mi(t.expected,e):T(t.expected,e,Xi)}function Ea(t,e){let n=Ji(t,e);return n&&p(t?.since?i.lateSince:i.lateExpected,{date:n})}function Ca(t,e){let n=Ji(t,e);return n&&p(t?.since?i.lateSinceLabel:i.lateExpectedLabel,{date:n})}function es(t,e,n,r){let s=r?Ca(e,n):Ea(e,n);if(s)return s;let o=t.attention[0];switch(o?.reason){case"window_missed":{let a=q(o.window_start,o.window_end,n);return a?p(r?i.windowMissedAtLabel:i.windowMissedAt,{window:a}):r?i.windowMissedLabel:i.windowMissed}case"late":{if(!o.expected)return i.lateGroup;let a=T(o.expected,n,Xi),d=o.since?r?i.lateSinceLabel:i.lateSince:r?i.lateExpectedLabel:i.lateExpected;return p(d,{date:a})}case"stuck":return zn(o.days);case"delayed":return i.delayed;default:return null}}function ts(t,e,n){return es(t,e??null,n,!1)}function ns(t){return!t.restricted&&A(t)===null}function rs(t){return t!==void 0&&t>1?p(i.packages,{count:String(t)}):null}function Hn(t){return t.restricted?null:ut(t.merchant)??ut(t.name)}function Ye(t){return t.restricted?i.privateParcel:Hn(t)??i.unknownSeller}function Un(t){if(t.restricted)return null;let e=ut(t.pickup_code);return e?p(i.pin,{code:e}):null}function is(t,e){let n=e.placement??null,r=[],s=A(t);if(s&&r.push(s),e.showStatus){let u=V(t.status);u&&r.push(u)}let o=rs(e.count);o&&r.push(o),e.showRange&&n&&n.from!==n.to&&r.push(C(n.from,n.to,e.locale));let a=Zi(t,n,e.locale);a&&r.push(a);let d=e.showEstimate?ss(t):null;return d&&r.push(jt(d,e.locale)),ns(t)&&r.push(i.carrierNotKnown),r.join(" \xB7 ")}function ss(t){return t.restricted||O(t)!==null?null:t.estimate}var Pa=/^\d{1,3}\s*[x×]\s+/i,La=/\s*(?:[,;(|[]|\s[-–—]\s)/,Qi=8;function ut(t){if(typeof t!="string")return null;let e=t.replace(/\s+/g," ").trim();return e||null}function os(t){let e=t.replace(Pa,""),n=e.search(La);return(n>0?e.slice(0,n):e).trim()||t}function as(t){let e=os(t).split(" ").slice(0,3);for(;e.length>1&&e.join(" ").length>24;)e.pop();return e.join(" ")}function Ia(t){let e=os(t).split(" "),n=e[0]??t;return n.length<4&&e.length>1?`${n} ${e[1]}`:n}function xe(t){if(t.restricted)return null;let e=(t.items??[]).map(ut).filter(s=>s!==null);if(e.length===0)return null;if(e.length===1)return e[0]??null;let n=e.map(e.length===2?as:Ia),r=n.slice(0,Qi);return n.length>Qi&&r.push("\u2026"),`${p(i.itemsCount,{count:String(e.length)})} \xB7 ${r.join(", ")}`}function ls(t){let e=(t.items??[]).map(ut).filter(s=>s!==null),n=e[0];if(t.restricted||n===void 0)return null;let r=as(n);return e.length>1?p(i.itemsMore,{name:r,count:String(e.length-1)}):r}function ds(t){let e=t.length===1?t[0]:void 0;if(e!==void 0){let r=xe(e);return r?p(i.possibly,{items:r}):null}let n=[...new Set(t.map(ls).filter(r=>r!==null))];return n.length?p(i.possibly,{items:n.join(i.possiblyOr)}):null}function cs(t,e){let{locale:n}=e,r=e.placement??null,s=es(t,r,n,!0),o=s?[s,Ye(t)]:[Ye(t)],a=rs(e.count);a&&o.push(a);let d=A(t);d?o.push(p(i.carrierIs,{carrier:d})):ns(t)&&o.push(i.carrierNotKnownLabel);let u=V(t.status),h=r?T(r.from,n):"";switch(r?.kind){case"delivered":o.push(p(i.deliveredOn,{date:h}));break;case"returned":o.push(p(i.returnedOn,{date:h}));break;case"pickup":o.push(p(i.readyForPickupSince,{date:h}));break;case"status":o.push(p(i.statusOn,{status:u,date:h}));break;case"late":u&&o.push(u);break;case"eta":u&&o.push(u),o.push(p(i.expectedOn,{date:C(r.from,r.to,n)}));break;default:{u&&o.push(u);let f=r?null:ss(t);f&&o.push(p(i.estimatedOn,{date:C(f.start,f.end,n)}));break}}let g=Zi(t,r,n);g&&o.push(g);let m=xe(t);if(m?o.push(m):e.possibly&&!t.restricted&&o.push(e.possibly),!t.restricted){t.ai?o.push(i.aiBadgeLabel):t.ai_filled&&o.push(i.aiFilledLabel),t.auto_merged&&o.push(i.autoMergedLabel),t.inferred&&o.push(i.inferredLabel),t.awaiting_number&&o.push(i.awaitingNumberLabel);let f=Un(t);f?o.push(f):t.has_code&&o.push(i.hasCode)}return(t.private||t.restricted)&&o.push(i.privateLabel),e.continuesBefore&&o.push(i.continuesBefore),e.continuesAfter&&o.push(i.continuesAfter),o.join(", ")}function Ue(t){let e=t?.trim();if(!e)return null;if(e.length<=6)return e;let n=e.replace(/[^0-9a-z_]/gi,""),r="",s=0;for(let o=n.length-1;o>=0&&s<5;o-=1){let a=n.charAt(o);r=a+r,a!=="_"&&(s+=1)}return`\u2026${r.replace(/^_+/,"")}`}var Dn=3;function Oa(t){let e=t.restricted?[]:t.senders??[];if(!e.length)return null;let n=e.slice(0,Dn).map(r=>{let s=r.source!=="email",o=r.count<=1,a=s?o?i.candidateUpdate:i.candidateUpdates:o?i.candidateEmail:i.candidateEmails;return p(a,{count:String(r.count),name:r.name})});return e.length>Dn&&n.push(p(i.candidateMore,{count:String(e.length-Dn)})),n.join(", ")}function Ma(t){let e=t.restricted?[]:t.senders??[],n=r=>r.source!=="email";return e.length&&e.every(n)?i.trackingNoItems:e.some(r=>r.carrier)&&e.every(r=>r.carrier||n(r))?i.carrierEmailsNoItems:i.itemsNotKnown}function Na(t,e){let n=t.delivered_at??t.status_time,r=t.delivered_at?t.delivered_undated:t.status_undated,s=t.delivered_at?t.delivered_timeless:t.status_timeless;if(r)return s&&Q(n,e)||i.dateNotKnownInline;if(!t.inferred){let d=ie(n,e);if(d)return d}let o=e.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,a=I(n,o);return a?C(a,a,e):null}function pt(t,e){let n=t.amazon_tracking;if(!n)return null;let r=n.timeless?Q(n.delivered,e):ie(n.delivered,e);return r?n.place?p(i.amazonTrackingAt,{when:r,place:n.place}):p(i.amazonTracking,{when:r}):null}function Qe(t,e){let n=[V(t.status)];if(ee(t)){let a=O(t);n.push(a?C(a.start,a.end,e):null,q(t.window_start,t.window_end,e))}else n.push(Na(t,e));let r=[A(t)??i.carrierNotKnown],s=Ue(t.tracking_number);s&&r.push(p(i.numberTail,{tail:s}));let o=Ue(t.order_numbers[0]);return o&&r.push(p(i.orderTail,{tail:o})),{title:Ye(t),when:n.filter(Boolean).join(" \xB7 "),carrier:r.join(" \xB7 "),items:xe(t),emails:Oa(t),noItems:Ma(t)}}function ht(t,e){let n=Qe(t,e);return[n.title,n.items,n.carrier,n.when].filter(Boolean).join(" \xB7 ")}var Fn=3;function us(t){let e=t.slice(0,Fn).map(n=>{let r=ls(n)??Ye(n),s=Ue(n.order_numbers[0]);return s?p(i.couldAlsoBeOrder,{items:r,tail:s}):r});return e.length?(t.length>Fn&&e.push(p(i.candidateMore,{count:String(t.length-Fn)})),p(i.couldAlsoBe,{list:e.join("; ")})):null}var ps="var(--pink-color, #e91e63)",Ze="mdi:package-up",Da={email:i.pickupRuleEmail,next_working_day:i.pickupRuleNextWorkingDay,assumed:i.pickupRuleAssumed};function hs(t){let e=t?.replace(/\s+/g," ").trim();return e||null}function Se(t,e){return t.received||t.picked_up!==null||v(t.day,e)<0}function ms(t,e){return!t.restricted&&t.pickup!==null&&!Se(t,e)}function fs(t,e){return!t.restricted&&t.picked_up!==null&&!t.received&&v(t.day,e)>=0}function se(t){return t.restricted?i.privateReturn:hs(t.merchant)??i.unknownSeller}function Bn(t){return t?Da[t]:null}function gs(t){return t.restricted?null:A(t)}function mt(t,e){return t.received?i.returnReceived:t.picked_up!==null?i.returnPickedUp:t.pickup===null?i.returnStarted:Se(t,e)?i.returnPickedUp:i.returnPickup}function _s(t,e){let n=mt(t,e),r=gs(t);return r?`${n} \xB7 ${r}`:n}function bs(t,e,n){let r=t.restricted?null:hs(t.merchant),s=[t.restricted?i.privateReturn:r?p(i.returnTo,{merchant:r}):i.returnPlain],o=T(t.day,e),a=t.picked_up===null?"":ie(t.picked_up,e);if(a)s.push(p(i.pickedUpOn,{date:a}));else if(t.pickup===null)s.push(p(i.returnStartedOn,{date:o}));else if(Se(t,n))v(t.day,n)<=0&&s.push(p(i.pickedUpOn,{date:o}));else{s.push(p(i.pickupOn,{date:o}));let h=Bn(t.pickup_rule);h&&s.push(h)}t.received&&s.push(i.receivedByShopLabel);let d=gs(t);d&&s.push(p(i.carrierIs,{carrier:d}));let u=xe(t);return u&&s.push(u),(t.private||t.restricted)&&s.push(i.privateLabel),s.join(", ")}function vs(t,e){return t.filter(n=>n.parcel_ids.includes(e))}function fe(t,e){let n=I(t.status_time,e.timeZone);switch(t.status){case"cancelled":return null;case"delivered":{let o=I(t.delivered_at,e.timeZone)??n;return o?{kind:"delivered",from:o,to:o}:null}case"returned":return n?{kind:"returned",from:n,to:n}:null;case"ready_for_pickup":{let o=n??e.today;return{kind:"pickup",from:o,to:ri(o,e.today)}}default:break}let{today:r}=e,s=O(t);return s?!t.archived&&v(s.end,r)<0?{kind:"late",from:r,to:r,expected:s.end}:{kind:"eta",from:s.start,to:s.end}:(t.status==="attempted"||t.status==="exception")&&n?!t.archived&&v(n,r)<0?{kind:"late",from:r,to:r,expected:n,since:!0}:{kind:"status",from:n,to:n}:null}function Kt(t){return t.type==="parcel"?t.parcel.id:`return:${t.ret.id}`}function Te(t){return t.type==="parcel"&&t.placement.kind==="late"}function ys(t){return t.window_start??t.window_end??"~"}function ze(t,e){return t<e?-1:t>e?1:0}function Fa(t,e){return ze(ys(t.parcel),ys(e.parcel))||ze(k(t.parcel).toLowerCase(),k(e.parcel).toLowerCase())||ze(t.parcel.id,e.parcel.id)}function Ha(t,e){return ze(se(t.ret).toLowerCase(),se(e.ret).toLowerCase())||ze(t.ret.id,e.ret.id)}function Ua(t,e){let n=t.startCol-e.startCol||Number(Te(e))-Number(Te(t))||e.endCol-e.startCol-(t.endCol-t.startCol)||(t.type===e.type?0:t.type==="parcel"?-1:1);return n||(t.type==="parcel"&&e.type==="parcel"?Fa(t,e):t.type==="return"&&e.type==="return"?Ha(t,e):0)}function ws(t,e,n,r,s=[]){let o=ni(e),a=J(e,6),d=[];for(let m of t){if(m.not_mine||m.archived&&!r.showArchived)continue;let f=fe(m,n);!f||v(f.to,e)<0||v(f.from,a)>0||d.push({type:"parcel",parcel:m,members:[m],placement:f,startCol:Math.max(0,G(e,f.from)),endCol:Math.min(6,G(e,f.to)),continuesBefore:v(f.from,e)<0,continuesAfter:v(f.to,a)>0,lane:0})}let u=Ln(d,m=>In(m.parcel,m.placement.kind,m.placement.from,m.placement.to,m.placement.expected??"",m.placement.since?"since":"")).map(m=>({...m.reduce((_,w)=>Ve(w.parcel,_.parcel)<0?w:_),members:m.map(_=>_.parcel).sort(Ve)}));for(let m of s){if(m.archived&&!r.showArchived||v(m.day,e)<0||v(m.day,a)>0)continue;let f=G(e,m.day);u.push({type:"return",ret:m,day:m.day,startCol:f,endCol:f,continuesBefore:!1,continuesAfter:!1,lane:0})}u.sort(Ua);let h=[];for(let m of[...u.filter(Te),...u.filter(f=>!Te(f))]){let f=o.map((w,E)=>E).slice(m.startCol,m.endCol+1),_=h.find(w=>f.every(E=>!w[E]));_||(_=o.map(()=>!1),h.push(_));for(let w of f)_[w]=!0;m.lane=h.indexOf(_)}let g=o.map((m,f)=>u.filter(_=>_.startCol<=f&&f<=_.endCol).sort((_,w)=>_.lane-w.lane));return{start:e,end:a,days:o,items:u,lanes:h.length,perDay:g,busy:g.map(m=>m.length>0)}}function ks(t,e,n){let r=J(e,6),s=me(n.today)===e;return t.filter(o=>{if(!o.not_mine||o.restricted)return!1;let a=fe({...o,archived:!1},n);return a?v(a.to,e)>=0&&v(a.from,r)<=0:s&&ee(o)}).sort((o,a)=>ze(k(o).toLowerCase(),k(a).toLowerCase())||ze(o.id,a.id))}function Gt(t,e){return t.attention.length>0||fe(t,e)?.kind==="late"}function $s(t,e){let n=new Set;for(let r of t)Gt(r,e)&&n.add(r.shipment_group??r.id);return n.size}function xs(t,e,n){let r=new Set,s=null;for(let o of t){let a=fe(o,n);!a||v(a.from,e)<=0||!Gt(o,n)||(r.add(o.shipment_group??o.id),(s===null||v(a.from,s)<0)&&(s=a.from))}return s===null?null:{count:r.size,first:s}}function zn(t){return t===null?i.stuckNoDays:t===1?i.stuckOne:p(i.stuckDays,{count:String(t)})}function Ss(t,e){switch(t.reason){case"window_missed":{let n=q(t.window_start,t.window_end,e);return n?p(i.noticeWindowMissed,{window:n}):i.windowMissedLabel}case"late":{if(!t.expected)return i.lateGroup;let n=T(t.expected,e,$e);return p(t.since?i.noticeLateSince:i.noticeLate,{date:n})}case"stuck":{let n=zn(t.days),r=ie(t.last_news,e);return r?p(i.noticeStuck,{stuck:n,when:r}):p(i.noticeStuckNoWhen,{stuck:n})}case"delayed":{let n=ie(t.at,e);return n?p(i.noticeDelayed,{when:n}):i.noticeDelayedNoWhen}}}function jt(t,e,n){return p(i.estimated,{date:C(t.start,t.end,e,n)})}function za({low:t,high:e}){return t!==e?p(i.estimateDayRange,{low:String(t),high:String(e)}):t===0?i.estimateSameDay:t===1?i.estimateOneDay:p(i.estimateDays,{count:String(t)})}function Ts(t,e){let n=String(t.samples),r=A(e)??i.estimateThisCarrier,s=t.scope==="shop_carrier"?p(i.estimateShopCarrier,{count:n,carrier:r}):t.scope==="carrier"?p(i.estimateCarrier,{count:n,carrier:r}):p(i.estimateShop,{count:n}),o=t.basis==="ordered"?i.estimateAfterOrder:i.estimateAfterShipping;return p(i.estimateReason,{deliveries:s,days:za(t),after:o})}var Be=_e(class extends ae{constructor(t){if(super(t),t.type!==Y.ATTRIBUTE||t.name!=="class"||t.strings?.length>2)throw Error("`classMap()` can only be used in the `class` attribute and must be the only part in the attribute.")}render(t){return" "+Object.keys(t).filter(e=>t[e]).join(" ")+" "}update(t,[e]){if(this.st===void 0){this.st=new Set,t.strings!==void 0&&(this.nt=new Set(t.strings.join(" ").split(/\s/).filter(r=>r!=="")));for(let r in e)e[r]&&!this.nt?.has(r)&&this.st.add(r);return this.render(e)}let n=t.element.classList;for(let r of this.st)r in e||(n.remove(r),this.st.delete(r));for(let r in e){let s=!!e[r];s===this.st.has(r)||this.nt?.has(r)||(s?(n.add(r),this.st.add(r)):(n.remove(r),this.st.delete(r)))}return L}});function W(t){if(typeof t!="string")return null;let e=t.trim();if(!e)return null;let n;try{n=new URL(e)}catch{return null}return n.protocol!=="https:"||!n.hostname||n.username||n.password?null:n.href}var Rs={parcel:/^p_[0-9a-f]{1,64}$/,return:/^ret_[0-9a-f]{1,64}$/};function As(t){return Object.hasOwn(Rs,t)}function Es(t){try{return decodeURIComponent(t.replaceAll("+"," "))}catch{return t}}function Cs(t){return t.replace(/^\?/,"").split("&").filter(e=>e!=="")}function Ps(t){let e=t.indexOf("=");return Es(e<0?t:t.slice(0,e))}function Ls(t){for(let e of Cs(t)){let n=Ps(e);if(!As(n))continue;let r=e.indexOf("="),s=r<0?"":Es(e.slice(r+1));if(Rs[n].test(s))return{kind:n,id:s}}return null}function Is(t){let e=Cs(t),n=e.filter(r=>!As(Ps(r)));return n.length===e.length?t:n.length?`?${n.join("&")}`:""}function qt(t){return`.chip[data-parcels~="${CSS.escape(t)}"] button.chip-main`}function Os(t,e,n,r){let s=e?"true":"false";return l`<div class="merge-note">
    <ha-icon icon=${t.icon} aria-hidden="true"></ha-icon>
    <span class="merge-label"
      >${t.label}${t.detail?l` <span class="merge-detail">${t.detail}</span>`:c}</span
    >
    <button
      type="button"
      class="link-btn"
      aria-label=${t.undoLabel}
      aria-disabled=${s}
      @click=${n}
    >
      ${i.undo}
    </button>
    <button
      type="button"
      class="link-btn"
      aria-label=${t.keepLabel}
      aria-disabled=${s}
      @click=${r}
    >
      ${i.keep}
    </button>
  </div>`}function Ba(t,e,n){let r=n&&(t.tracking_number?.trim()??null)||null;return{title:r?`${e} ${r}`:e,detail:r}}function Wa(t,e,n){let{title:r,detail:s}=e;return Os({icon:"mdi:call-merge",label:i.autoMerged,detail:s,undoLabel:p(i.undoMergeLabel,{title:r}),keepLabel:p(i.keepMergeLabel,{title:r})},n.busy,()=>n.onUndoMerge(t),()=>n.onKeepMerge(t))}function ja(t,e,n){let{title:r,detail:s}=e;return Os({icon:"mdi:package-variant-closed-check",label:i.inferred,detail:s,undoLabel:p(i.undoInferredLabel,{title:r}),keepLabel:p(i.keepInferredLabel,{title:r})},n.busy,()=>n.onUndoInferred(t),()=>n.onKeepInferred(t))}function Ka(t,e,n){let{title:r}=e,s=W(t.order_link),o=n.onAddNumber;return l`<div class="merge-note" data-awaiting-number>
    <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
    <span class="merge-label">${i.awaitingNumber}</span>
    ${s?l`<a
          class="link-btn"
          href=${s}
          target="_blank"
          rel="noopener noreferrer"
          aria-label=${`${p(i.openOrderPageLabel,{title:r})} ${i.opensInNewTab}`}
          >${i.openOrderPage}</a
        >`:c}
    ${o?l`<button
          type="button"
          class="link-btn"
          aria-label=${p(i.addTrackingNumberLabel,{title:r})}
          @click=${a=>o(t,a.currentTarget)}
        >
          ${i.addTrackingNumber}
        </button>`:c}
  </div>`}var Wn="\xA0";function Xe(t,e){let{locale:n}=e,r=e.placement??null,s=e.members&&e.members.length>1?e.members:[t],o=s.length>1,a=Ci(t,s),d=k(a),u=Un(a),h=xe(a),g=h===null&&!a.restricted?e.possibly??null:null,m=cs(a,{locale:n,placement:r,count:s.length,continuesBefore:e.continuesBefore,continuesAfter:e.continuesAfter,possibly:g}),f=is(a,{locale:n,placement:r,count:s.length,showStatus:e.showStatus,showRange:e.showRange,showEstimate:e.showEstimate}),_=ts(a,r,n),w={chip:!0,late:r?.kind==="late",attention:_!==null,"cont-before":e.continuesBefore===!0,"cont-after":e.continuesAfter===!0,returned:a.status==="returned"},E={...e.position,"--chip-color":ct(a.status)},x=l`<span class="chip-row" aria-hidden=${a.restricted?"true":c}>
    ${e.continuesBefore?l`<span class="cont">‹</span>`:c}
    ${e.statusIcon?l`<ha-icon class="status-icon" icon=${Ni(a.status)} aria-hidden="true"></ha-icon>`:a.status==="delivered"?l`<span class="check">✓</span>`:c}
    <span class="chip-text">
      ${_?l`<span class="chip-flag">${_}</span>`:c}
      <span class=${Be({"chip-title":!0,unknown:!a.restricted&&Hn(a)===null})}
        >${Ye(a)}</span
      >
      <span class="chip-line">
        <span class="chip-meta">${f||Wn}</span>
        ${u?l`<span class="chip-pin">${u}</span>`:c}
      </span>
      <span
        class=${Be({"chip-items":!0,unknown:h===null&&g===null&&!a.restricted,possibly:g!==null})}
        >${h??g??(a.restricted?Wn:i.itemsNotKnown)}</span
      >
    </span>
    ${(a.ai||a.ai_filled)&&!a.restricted?l`<span class="badge ai">${i.aiBadge}</span>`:c}
    ${a.has_code&&!u&&!a.restricted?l`<ha-icon class="lock" icon="mdi:dialpad" title=${i.hasCode}></ha-icon>`:c}
    ${a.private||a.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:c}
    ${e.continuesAfter?l`<span class="cont">›</span>`:c}
  </span>`;return a.restricted?l`<div class=${Be(w)} style=${Z(E)}>
      <div class="chip-main" title=${m}>
        <span class="sr-only">${m}</span>
        ${x}
      </div>
    </div>`:l`<div
    class=${Be(w)}
    style=${Z(E)}
    data-parcel-id=${a.id}
    data-parcels=${s.map(P=>P.id).join(" ")}
  >
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${m}
      title=${m}
      @click=${P=>e.onOpen(t,P.currentTarget)}
    >
      ${x}
    </button>
    ${s.map(P=>{let Pe=Ba(P,d,o);return l`${P.auto_merged?Wa(P,Pe,e):c}${P.inferred?ja(P,Pe,e):c}${P.awaiting_number&&!P.restricted?Ka(P,Pe,e):c}`})}
  </div>`}function jn(t){return`.chip[data-return-id="${CSS.escape(t)}"] button.chip-main`}function Vt(t,e){let n=bs(t,e.locale,e.today),r=xe(t),s={chip:!0,return:!0,done:Se(t,e.today)},o={...e.position,"--chip-color":ps},a=l`<span class="chip-row" aria-hidden=${t.restricted?"true":c}>
    <ha-icon class="ret-icon" icon=${Ze}></ha-icon>
    <span class="chip-text">
      <span class="chip-title">${se(t)}</span>
      <span class="chip-line">
        <span class="chip-meta">${_s(t,e.today)}</span>
      </span>
      <span class="chip-items">${r??Wn}</span>
    </span>
    ${t.private||t.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:c}
  </span>`;return t.restricted?l`<div class=${Be(s)} style=${Z(o)}>
      <div class="chip-main" title=${n}>
        <span class="sr-only">${n}</span>
        ${a}
      </div>
    </div>`:l`<div class=${Be(s)} style=${Z(o)} data-return-id=${t.id}>
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${n}
      title=${n}
      @click=${d=>e.onOpen(t,d.currentTarget)}
    >
      ${a}
    </button>
  </div>`}function Ms(t,e){return e&&!t.restricted&&!t.archived&&ee(t)&&O(t)===null}function Yt(t){return typeof t=="number"&&Number.isInteger(t)&&t>0?t:0}function Kn(t){let e=t!==null&&typeof t=="object"?t:{};return{read:Yt(e.read),queued:Yt(e.queued),gone:Yt(e.gone),failed:Yt(e.failed)}}function Qt(t,e,n){return t<=0?null:t===1?e:p(n,{count:t})}function Ns(t,e){if(t.read+t.gone+t.failed===0)return i.checkAgainNoEmails;let n=[Qt(t.read,i.checkAgainReadOne,i.checkAgainReadMany),Qt(t.gone,i.checkAgainGoneOne,i.checkAgainGoneMany),Qt(t.failed,i.checkAgainFailedOne,i.checkAgainFailedMany)];return t.queued>0?n.push(Qt(t.queued,i.checkAgainQueuedOne,i.checkAgainQueuedMany),e.mode==="suggest"?i.checkAgainSuggest:i.checkAgainAuto):t.read>0&&n.push(e.enabled?i.checkAgainNothingForAi:i.checkAgainAiOff),n.filter(r=>r!==null).join(" ")}function S(t){return typeof t=="object"&&t!==null&&!Array.isArray(t)}function b(t){return typeof t=="string"?t:null}function $(t){return typeof t=="string"?t:""}function z(t){return Array.isArray(t)?t.filter(e=>typeof e=="string"):[]}function y(t){return typeof t=="string"&&t!==""?t:null}function te(t){return Number.isSafeInteger(t)&&t>0?t:0}function Ga(t){return typeof t=="number"&&Number.isFinite(t)&&t>=0?t:null}function U(t,e){if(!Array.isArray(t))return[];let n=[];for(let r of t){let s=e(r);s!==null&&n.push(s)}return n}function qa(t){if(!S(t))return null;let e=W(t.url);return e?{url:e,order:b(t.order)}:null}function Va(t){return t==="shop"||t==="return"||t==="shipment"||t==="quiet"?t:null}function Ya(t){return Ei.includes(t)?t:null}function Je(t){return K(t)?t:null}function ft(t){return t==="ai"||t==="manual"||t==="seventeentrack"||t==="parcelapp"?t:"parser"}function Qa(t){return typeof t=="string"&&t?ft(t):null}function Za(t){return!S(t)||!y(t.origin)?null:{origin:$(t.origin),at:$(t.at),reason:$(t.reason)}}function Xa(t){if(!S(t))return null;let e=y(t.delivered);return e?{delivered:e,timeless:t.timeless===!0,place:y(t.place)}:null}function Gn(t){return Number.isSafeInteger(t)&&t>=0?t:null}function Ja(t){return!S(t)||!Ut.includes(t.reason)?null:{reason:t.reason,expected:Je(t.expected),since:t.since===!0,days:Gn(t.days),last_news:y(t.last_news),window_start:y(t.window_start),window_end:y(t.window_end),at:y(t.at)}}function el(t){if(!S(t))return null;let e=Je(t.start),n=Je(t.end),r=Gn(t.low),s=Gn(t.high),o=t.basis==="shipped"||t.basis==="ordered"?t.basis:null,a=t.scope==="shop_carrier"||t.scope==="carrier"||t.scope==="shop"?t.scope:null;return!e||!n||n<e||r===null||s===null||r>s||!o||!a?null:{start:e,end:n,low:r,high:s,samples:te(t.samples),basis:o,scope:a}}function tl(t){if(!S(t))return null;let e=Je(t.last_day);return e?{last_day:e,typical:t.typical===!0,report:t.report===!0}:null}function nl(t){if(!S(t))return null;let e=y(t.name);return e?{name:e,source:t.source==="seventeentrack"||t.source==="parcelapp"?t.source:"email",carrier:t.carrier===!0,count:Math.max(1,te(t.count))}:null}function Zt(t){if(!S(t))return null;let e=y(t.id);return e?{id:e,merchant:b(t.merchant),seller:b(t.seller),name:b(t.name),carrier:b(t.carrier),carrier_name:b(t.carrier_name),tracking_number:b(t.tracking_number),tracking_url:b(t.tracking_url),manage_url:W(t.manage_url),live_url:W(t.live_url),order_links:U(t.order_links,qa),status:$(t.status),status_time:b(t.status_time),status_undated:t.status_undated===!0,status_timeless:t.status_timeless===!0,eta_start:b(t.eta_start),eta_end:b(t.eta_end),window_start:b(t.window_start),window_end:b(t.window_end),eta_source:Qa(t.eta_source),delivered_at:b(t.delivered_at),delivered_undated:t.delivered_undated===!0,delivered_timeless:t.delivered_timeless===!0,status_reported:t.status_reported===!0,next_attempt:Je(t.next_attempt),collect_by:Je(t.collect_by),left_at:Ya(t.left_at),inferred:t.inferred===!0,inferred_reason:Va(t.inferred_reason),delivered_by_hand:t.delivered_by_hand===!0,pickup_point:b(t.pickup_point),pickup_code:b(t.pickup_code),has_code:t.has_code===!0,order_numbers:z(t.order_numbers),references:z(t.references),items:z(t.items),private:t.private===!0,owners:z(t.owners),source:ft(t.source),ai:t.ai===!0,ai_filled:t.ai_filled===!0,auto_merged:Za(t.auto_merged),provisional:t.provisional===!0,archived:t.archived===!0,not_mine:t.not_mine===!0,origins:z(t.origins),shipment_group:y(t.shipment_group),restricted:t.restricted===!0,senders:U(t.senders,nl),ordered_at:y(t.ordered_at),shipped_at:y(t.shipped_at),amazon_tracking:Xa(t.amazon_tracking),awaiting_number:t.awaiting_number===!0,order_link:W(t.order_link),attention:U(t.attention,Ja),estimate:el(t.estimate),return_window:tl(t.return_window),return_reminder:t.return_reminder===!0,home_event_at:y(t.home_event_at)}:null}function rl(t){return S(t)?{kind:$(t.kind),merchant:b(t.merchant),carrier:b(t.carrier),tracking_numbers:z(t.tracking_numbers),order_numbers:z(t.order_numbers),eta_start:b(t.eta_start),eta_end:b(t.eta_end),window_start:b(t.window_start),window_end:b(t.window_end),pickup_point:b(t.pickup_point),pickup_code:b(t.pickup_code),items:z(t.items),amazon_shipment_id:b(t.amazon_shipment_id),reference:b(t.reference)}:null}function il(t){if(!S(t))return null;let e=y(t.id);return e?{id:e,created:$(t.created),received:b(t.received),sender:$(t.sender),sender_domain:$(t.sender_domain),sender_org:$(t.sender_org),subject:$(t.subject),mailbox_owner:b(t.mailbox_owner),reason:$(t.reason),authenticated:t.authenticated===!0,trusted_sender:t.trusted_sender===!0,known_sender:t.known_sender===!0,free_mail:t.free_mail===!0,checks:ol(t.checks),fill:t.fill===!0,errors:Ds(t.errors),notes:Ds(t.notes),source:t.source==="ai"?"ai":"parser",suggestion:rl(t.suggestion)}:null}var sl=/^[a-z0-9_]{1,40}$/;function Ds(t){if(!Array.isArray(t))return[];let e=t.filter(n=>typeof n=="string"&&sl.test(n));return[...new Set(e)]}function ol(t){if(!S(t))return null;let e=te(t.headers),n=t.used;return{headers:e,servers:Array.isArray(t.servers)?t.servers.map(r=>typeof r=="string"?r:""):[],used:Number.isSafeInteger(n)&&n>=0&&n<e?n:null,dkim:$(t.dkim),dmarc:$(t.dmarc),spf:$(t.spf),originals:te(t.originals)}}function al(t){if(!S(t))return null;let e=y(t.id);return e?{id:e,created:$(t.created),received:b(t.received),sender:$(t.sender),sender_domain:$(t.sender_domain),subject:$(t.subject),removed:t.removed===!0}:null}function ll(t){if(!S(t))return null;let e=y(t.id),n=Zt(t.parcel),r=U(t.candidates,Zt);return!e||!n||!r.length?null:{id:e,reason:$(t.reason),merchant:b(t.merchant),day:K(t.day)?t.day:null,parcel:n,candidates:r}}function dl(t){return t==="suggest"||t==="auto"?t:"off"}function cl(t,e=Date.now()){let n=S(t)?t:{},r=y(n.time_zone)??"UTC",s=K(n.today)?n.today:I(new Date(e).toISOString(),r)??"1970-01-01";return{user_is_admin:n.user_is_admin===!0,ai_enabled:n.ai_enabled===!0,ai_mode:dl(n.ai_mode),ai_queue:te(n.ai_queue),ai_queue_seconds:Ga(n.ai_queue_seconds),dashboard_url:$(n.dashboard_url),seventeentrack:n.seventeentrack===!0,time_zone:r,today:s}}function ul(t){let e=S(t)?t:{};return{count:te(e.count),senders:z(e.senders).filter(Boolean),unnamed:te(e.unnamed),newest:b(e.newest)}}function Fs(t){let e=S(t)?t:{};return{read:te(e.read),failed:te(e.failed),gone:te(e.gone)}}function pl(t){if(!S(t))return null;let e=y(t.domain);return e?{domain:e,updated:b(t.updated)}:null}function Hs(t){let e=S(t)?t:{};return{domain:$(e.domain),rechecking:te(e.rechecking)}}function Us(t,e=Date.now()){let n=S(t)?t:{};return{parcels:U(n.parcels,Zt),returns:U(n.returns,fl),review:U(n.review,il),merge_suggestions:U(n.merge_suggestions,ll),filtered:U(n.filtered,al),ignored_senders:U(n.ignored_senders,pl),unread_emails:ul(n.unread_emails),settings:cl(n.settings,e)}}function hl(t){return t==="email"||t==="next_working_day"||t==="assumed"?t:null}function ml(t){return S(t)?{time:b(t.time),label:$(t.label),source:ft(t.source)}:null}function fl(t){if(!S(t))return null;let e=y(t.id);return!e||!K(t.day)?null:{id:e,merchant:b(t.merchant),carrier:b(t.carrier),carrier_name:b(t.carrier_name),tracking_number:b(t.tracking_number),tracking_url:b(t.tracking_url),day:t.day,pickup:K(t.pickup)?t.pickup:null,pickup_rule:hl(t.pickup_rule),started:b(t.started),received:t.received===!0,picked_up:b(t.picked_up),order_numbers:z(t.order_numbers),items:z(t.items),parcel_ids:z(t.parcel_ids),emails:U(t.emails,ml),private:t.private===!0,owners:z(t.owners),archived:t.archived===!0,restricted:t.restricted===!0}}function gl(t){return t==="inferred"||t==="inferred_return"||t==="inferred_shipment"||t==="quiet"||t==="home"?t:ft(t)}function _l(t){if(!S(t))return null;let e={time:$(t.time),status:$(t.status),source:gl(t.source),label:$(t.label),undated:t.undated===!0,timeless:t.timeless===!0};if(t.status!=="home")return e;let n=Ai.find(r=>r===t.home);return n?{...e,source:"home",label:"",undated:!1,timeless:!1,home:n}:null}function bl(t){return S(t)?{id:$(t.id),merchant:b(t.merchant),number:$(t.number),placed_at:b(t.placed_at),parcel_ids:z(t.parcel_ids)}:null}function vl(t){if(!Array.isArray(t)||t.length!==2)return null;let[e,n]=t.map(te);return e&&n&&e<=n?[e,n]:null}function yl(t){if(!S(t))return null;let e=y(t.id);return e?{id:e,label:$(t.label),source:ft(t.source),sender_name:y(t.sender_name),name:y(t.name),time:b(t.time),status:y(t.status),kind:y(t.kind),event_time:y(t.event_time),undated:t.undated===!0,timeless:t.timeless===!0,dayless:t.dayless===!0,eta_start:K(t.eta_start)?t.eta_start:null,eta_end:K(t.eta_end)?t.eta_end:null,window_start:y(t.window_start),window_end:y(t.window_end),carrier:y(t.carrier),carrier_name:y(t.carrier_name),tracking_number:y(t.tracking_number),reference:y(t.reference),merchant:y(t.merchant),sent_by:y(t.sent_by),seller:y(t.seller),order_numbers:z(t.order_numbers),items:z(t.items),pickup_point:y(t.pickup_point),shipment:vl(t.shipment),email:t.email===!0,edits:t.edits===!0,part_of:y(t.part_of),split_blocked:y(t.split_blocked)}:null}function zs(t){if(!S(t))return null;let e=Zt(t.parcel);return e?{parcel:e,timeline:U(t.timeline,_l),orders:U(t.orders,bl),origins:U(t.origins,yl),contradicted:U(t.contradicted,y),elsewhere:U(t.elsewhere,y),merged_items_differ:t.merged_items_differ===!0}:null}var wl=6e4;function Re(t){let e=t?.trim();return e||null}function kl(t,e){let n=[t,...e],r=n.find(u=>u.status||u.kind)??t,s=n.find(u=>u.eta_start||u.window_start||u.window_end)??t,o=n.find(u=>u.carrier||u.carrier_name)??t,a=u=>n.find(h=>h[u]!==null&&h[u]!=="")?.[u]??t[u],d=u=>[...new Set(n.flatMap(h=>h[u]))];return{...t,status:r.status,kind:r.kind,event_time:r.event_time,undated:r.undated,timeless:r.timeless,dayless:r.dayless,eta_start:s.eta_start,eta_end:s.eta_end,window_start:s.window_start,window_end:s.window_end,carrier:o.carrier,carrier_name:o.carrier_name,tracking_number:a("tracking_number"),reference:a("reference"),merchant:a("merchant"),sent_by:a("sent_by"),seller:a("seller"),pickup_point:a("pickup_point"),shipment:a("shipment"),name:a("name"),order_numbers:d("order_numbers"),items:d("items")}}function $l(t){return t.edits?i.originEdits:t.email?Re(t.sender_name)??Re(t.label)??i.originEmail:Re(t.label)??Fe(t.source)}function xl(t,e){let n=[],s=(t.kind&&t.kind!=="unknown"&&t.kind!=="not_parcel"?dt(t.kind):"")||(t.status?V(t.status):"");if(s){n.push(s);let a=t.event_time?N(t.event_time):null,d=t.time?N(t.time):null;t.undated?n.push(t.timeless&&Q(t.event_time,e)||i.dateNotKnownInline):a!==null&&(d===null||Math.abs(a-d)>=wl)&&n.push(ie(t.event_time,e))}if(t.eta_start){let a=C(t.eta_start,t.eta_end??t.eta_start,e);n.push(p(i.expectedOn,{date:a}))}let o=q(t.window_start,t.window_end,e);return o&&n.push(o),n.join(" \xB7 ")}function Sl(t){let e=[],n=Re(t.sent_by),r=Re(t.merchant);n&&e.push(p(i.factSentBy,{name:n})),r&&r!==n&&e.push(p(i.factShop,{name:r}));let s=Re(t.seller);s&&e.push(p(i.factSeller,{name:s}));for(let g of t.order_numbers){let m=Ue(g);m&&e.push(p(i.orderTail,{tail:m}))}if(t.shipment){let[g,m]=t.shipment;e.push(p(i.factShipment,{n:String(g),total:String(m)}))}let o=A(t),a=Ue(t.tracking_number);o&&a?e.push(p(i.factCarrierNumber,{carrier:o,tail:a})):o?e.push(o):a&&e.push(p(i.numberTail,{tail:a}));let d=Ue(t.reference);d&&e.push(p(i.factReference,{tail:d}));let u=Re(t.pickup_point);u&&e.push(p(i.factPickup,{place:u}));let h=Re(t.name);return h&&e.push(p(i.factName,{name:h})),e}function Bs(t,e){let n=new Set(t.map(o=>o.id)),r=new Map;for(let o of t)o.part_of&&o.part_of!==o.id&&n.has(o.part_of)&&r.set(o.part_of,[...r.get(o.part_of)??[],o]);let s=[];for(let o of t){if(o.part_of&&o.part_of!==o.id&&n.has(o.part_of))continue;let a=r.get(o.id)??[],d=kl(o,a),u=$l(d),h=null;o.source==="ai"?h="all":a.length&&(h="part"),s.push({ids:[o.id,...a.map(g=>g.id)],lead:o.id,header:u,when:ie(o.time,e),said:xl(d,e),facts:Sl(d),items:d.items.filter(g=>g.trim()),ai:h,email:o.email,edits:o.edits,splitBlocked:o.split_blocked,sender:`${o.email?"email":o.source}:${u}`})}return s}function Ws(t){let e=new Map,n=new Map;for(let o of t){if(!o.email||o.edits)continue;let a=e.get(o.sender),d=[...o.facts,...o.items.map(u=>`\0${u}`)];a&&d.every(u=>a.has(u))&&n.set(o.sender,[...n.get(o.sender)??[],o]),e.set(o.sender,new Set([...a??[],...d]))}let r=new Map;for(let o of n.values())if(o.length>=2)for(let a of o)r.set(a.lead,o);let s=[];for(let o of t){let a=r.get(o.lead);if(!a){s.push({type:"row",row:o});continue}let d=a[a.length-1];d.lead===o.lead&&s.push({type:"repeats",key:d.lead,header:o.header,rows:a,latest:d})}return s}function js(t){let e=t.every(n=>n.email)?i.originsTitle:i.originsAndUpdatesTitle;return p(e,{count:String(t.length)})}function Ks(t,e){let n=new Set(e);return t.filter(r=>n.has(r.lead)).flatMap(r=>r.ids)}function Gs(t){switch(t){case null:return null;case"nothing_left":return i.splitBlockedNothingLeft;case"shared_number":case"shared_shipment":return i.splitBlockedShared;default:return i.splitBlockedOther}}function qs(t,e,n){let r=t.parcels[0];return t.review!==null?{notice:"review",follow:null,show:null}:t.parcels.includes(e)?{notice:"restored",follow:null,show:null}:r===void 0?{notice:"noParcel",follow:null,show:null}:n?{notice:"restored",follow:r,show:null}:{notice:"elsewhere",follow:null,show:r}}var Tl={restored:i.restoredNotice,elsewhere:i.restoredElsewhereNotice,review:i.restoredReviewNotice,noParcel:i.restoredNoParcelNotice},Vs={eta_start:"",eta_end:"",window_start:"",window_end:""},Rl=6;function Al(t){return t.map((e,n)=>({entry:e,index:n,time:N(e.time)??-1/0})).sort((e,n)=>n.time-e.time||n.index-e.index).map(({entry:e})=>e)}function qn(t){let e=t.auto_merged;return e?JSON.stringify([t.id,e.origin,e.at]):null}var Vn=class extends le{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_parcelId:{state:!0},_details:{state:!0},_loading:{state:!0},_loadError:{state:!0},_mode:{state:!0},_copyState:{state:!0},_dateForm:{state:!0},_formError:{state:!0},_numberForm:{state:!0},_numberError:{state:!0},_mergeTarget:{state:!0},_mergeQuery:{state:!0},_mergeOlder:{state:!0},_mergeHint:{state:!0},_splitSelection:{state:!0},_pendingPrivate:{state:!0},_pendingReminder:{state:!0},_checking:{state:!0},_checkStatus:{state:!0},_originsOpen:{state:!0},_openFolds:{state:!0},_originNotice:{state:!0},_settledMerge:{state:!0}};static styles=[F,ye,R`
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
      .copy-status {
        flex-basis: 100%;
      }
      .switch-row {
        margin-top: 12px;
      }
      .origins > summary {
        cursor: pointer;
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
      fieldset {
        margin: 0;
        padding: 0;
        border: none;
      }
      legend {
        margin-bottom: 8px;
        padding: 0;
      }
    `];_request=0;_checkRun=0;_loadedKey="";_rowsCache=null;constructor(){super(),this.snapshot=null,this.locale=Ge(void 0),this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._mode="view",this._copyState="idle",this._dateForm=Vs,this._formError=null,this._numberForm="",this._numberError=null,this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._splitSelection=[],this._pendingPrivate=null,this._pendingReminder=null,this._checking=!1,this._checkStatus=null,this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null}async open(e,n=null,r={}){this._parcelId=e,this._details=null,this._loadError=null,this._mode=r.mode==="number"&&this._parcel?.restricted!==!0?"number":"view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins(),this._load(),await this.showDialog(n),this.isOpen&&this._mode==="number"&&this.focusInDialog("[data-first]")}_switchTo(e){this._busy||e===this._parcelId||(this._parcelId=e,this._details=null,this._loadError=null,this._error=null,this._mode="view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkStatus=null,this._resetOrigins(),this._load(),this.focusAfterRender("[data-current-package]"))}_resetNumber(){this._numberForm="",this._numberError=null}_resetOrigins(){this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null}dialogClosed(){this._request+=1,this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._mode="view",this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins()}canLightDismiss(){return this._mode==="view"&&!this._busy}willUpdate(e){if(super.willUpdate(e),!e.has("snapshot")||!this.isOpen||!this.snapshot)return;this._pendingPrivate=null,this._pendingReminder=null;let n=this.snapshot.parcels.find(r=>r.id===this._parcelId);n&&JSON.stringify(n)!==this._loadedKey&&this._load()}get _parcel(){let e=this._parcelId;return e===null?null:this.snapshot?this.snapshot.parcels.find(n=>n.id===e)??null:this._details?.parcel??null}async _load(){let e=this.hass,n=this._parcelId;if(!e||n===null)return;let r=++this._request,s=this.snapshot?.parcels.find(o=>o.id===n);this._loadedKey=s?JSON.stringify(s):"",this._loading=!0,this._loadError=null;try{let o=await j(e,"get",{parcel_id:n});if(r!==this._request)return;let a=zs(o);if(!a)throw new Error(i.unknownError);this._details=a}catch(o){r===this._request&&(this._loadError=ne(o))}finally{r===this._request&&(this._loading=!1)}}renderContent(){let e=this._parcel;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?k(e):i.details}
          </h2>
          ${e?this._renderBadges(e):c}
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
          </div>`:c}
      ${this._mode==="view"?this._renderStatus():c}
      ${e&&!e.restricted?this._renderActions(e):c}
    `}_renderStatus(){let e=this._originNotice,n=this._busy?"true":"false";return l`<div class="dialog-status" role="status">
      ${e?l`<div class="alert" data-origin-notice>
            <ha-icon icon="mdi:email-check-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.text}</span>
            ${e.show?l`<button
                  type="button"
                  class="btn"
                  aria-label=${i.showOtherParcelLabel}
                  aria-disabled=${n}
                  @click=${()=>this._showParcel(e.show)}
                >
                  ${i.showOtherParcel}
                </button>`:c}
            ${e.undo?l`<button type="button" class="btn" aria-disabled=${n} @click=${e.undo}>
                  ${i.undo}
                </button>`:c}
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissOriginNotice}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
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
          </div>`:c}
    </div>`}_renderBadges(e){let n=e.ai?i.aiBadgeLabel:i.aiFilledLabel;return l`<div class="dialog-badges">
      <span class="badge" style=${Z({"--badge-color":ct(e.status)})}>
        ${V(e.status)}
      </span>
      ${(e.ai||e.ai_filled)&&!e.restricted?l`<span class="badge ai" title=${n}>
            ${i.aiBadge}<span class="sr-only">, ${n}</span>
          </span>`:c}
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${i.private}
          </span>`:c}
      ${e.provisional?l`<span class="badge info">${i.provisional}</span>`:c}
      ${this._returnsOf(e).length?l`<span class="badge return">
            <ha-icon icon=${Ze} aria-hidden="true"></ha-icon>${i.returnBadge}
          </span>`:c}
      ${e.archived?l`<span class="badge">${i.archived}</span>`:c}
    </div>`}_returnsOf(e){return e.restricted?[]:vs(this.snapshot?.returns??[],e.id)}_renderBody(e){if(!e)return this.snapshot||!this._loading&&!this._loadError?l`<p class="empty">${i.notFound}</p>`:this._renderLoadState();switch(this._mode){case"date":return this._renderDateForm();case"number":return this._renderNumberForm();case"merge":return this._renderMerge(e);case"split":return this._renderSplit();case"archive":return l`<p>${i.archiveQuestion}</p>`;default:return this._renderView(e)}}_renderLoadState(){return this._loadError?l`<div class="alert error" role="alert">
        <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${p(i.detailsError,{message:this._loadError})}</span>
        <button type="button" class="btn" @click=${this._load}>${i.retry}</button>
      </div>`:l`<p class="empty" role="status">${i.loadingDetails}</p>`}_renderView(e){let n=e.restricted;return l`
      ${!n&&(e.ai||e.ai_filled)?l`<div class="alert">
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
          </div>`:c}
      ${!n&&e.auto_merged?this._renderMergeNotice(e):c}
      ${!n&&e.inferred?this._renderInferredNotice(e):c}
      ${!n&&e.delivered_by_hand?this._renderHandNotice(e):c}
      ${!n&&e.not_mine?this._renderNotMineNotice(e):c}
      ${!n&&e.awaiting_number?this._renderAwaitingNotice(e):c}
      ${!n&&e.attention.length?this._renderAttentionNotice(e):c}
      ${!n&&e.provisional?l`<p class="hint">${i.provisionalHint}</p>`:c}
      ${n?c:this._renderPossible(e)}
      ${this._renderFacts(e)}
      ${n?c:l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              .checked=${M(this._pendingPrivate??e.private)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._togglePrivate}
            />
            <span>${i.fieldPrivate}</span>
          </label>`}
      ${!n&&e.return_window?l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              data-return-reminder
              .checked=${M(this._pendingReminder??e.return_reminder)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._toggleReminder}
            />
            <span
              >${e.return_window.report?i.fieldReportReminder:i.fieldReturnReminder}</span
            >
          </label>`:c}
      ${n?c:this._renderOrigins()}
      <h3 class="section-title">${i.timeline}</h3>
      ${this._details?this._renderTimeline(this._details.timeline):this._renderLoadState()}
    `}get _rows(){let e=this._details;if(!e)return[];let n=this._rowsCache;if(n?.details===e&&n.locale===this.locale)return n.rows;let r=Bs(e.origins,this.locale);return this._rowsCache={details:e,locale:this.locale,rows:r},r}get _splitRows(){return this._rows.filter(e=>!e.edits)}get _splitChosen(){let e=new Set(this._splitRows.map(n=>n.lead));return this._splitSelection.filter(n=>e.has(n))}_renderOrigins(){let e=this._rows;if(!e.length)return c;let n=this._splitRows.length>=2;return l`<details class="origins" .open=${this._originsOpen} @toggle=${this._onOriginsToggle}>
      <summary class="section-title" data-origins-summary>${js(e)}</summary>
      <p class="hint">${i.originsHint}</p>
      <ol class="origin-list">
        ${Ws(e).map(r=>this._renderOriginEntry(r,n))}
      </ol>
    </details>`}_renderOriginEntry(e,n){if(e.type==="row")return l`<li class="origin" data-origin=${e.row.lead}>
        ${this._renderOriginBody(e.row,!1)}${this._renderRowActions(e.row,n)}
      </li>`;let r=this._openFolds.has(e.key),s=e.latest.said;return l`<li class="origin fold">
      <span class="origin-line">
        <button
          type="button"
          class="link-btn fold-toggle"
          aria-expanded=${r?"true":"false"}
          @click=${()=>this._toggleFold(e.key)}
        >
          <ha-icon icon=${r?"mdi:chevron-up":"mdi:chevron-down"} aria-hidden="true"></ha-icon>
          ${p(i.originRepeats,{count:String(e.rows.length),sender:e.header})}
        </button>
        ${s?l`<span class="muted">· ${p(i.originRepeatsLatest,{said:s})}</span>`:c}
      </span>
      ${r?l`<ol class="origin-list">
            ${e.rows.map(o=>l`<li class="origin" data-origin=${o.lead}>
                ${this._renderOriginBody(o,!1)}${this._renderRowActions(o,n)}
              </li>`)}
          </ol>`:c}
    </li>`}_renderOriginBody(e,n){let r=c;e.items.length&&n?r=l`<span class="origin-line origin-items">
        ${e.items.map(o=>l`<span class="origin-item">${o}</span>`)}
      </span>`:e.items.length&&(r=l`<ul class="origin-items" aria-label=${i.originItems}>
        ${e.items.map(o=>l`<li>${o}</li>`)}
      </ul>`);let s=e.ai==="all"?i.originAiAll:i.originAiPart;return l`<span class="origin-line">
        <strong>${e.header}</strong>${e.when?l`<span class="muted"> · ${e.when}</span>`:c}${e.ai?l`<span class="muted"> · ${s}</span>`:c}
      </span>
      ${e.said?l`<span class="origin-line">${e.said}</span>`:c}
      ${e.facts.length?l`<span class="origin-line muted">${e.facts.join(" \xB7 ")}</span>`:c}
      ${r}`}_renderRowActions(e,n){let r=e.email&&this.snapshot?.settings.user_is_admin===!0;if(e.edits||!n&&!r)return c;let s=n?Gs(e.splitBlocked):null,o=this._busy?"true":"false",a=e.when?`${e.header} \xB7 ${e.when}`:e.header,d=c;return s?d=l`<span class="hint">${s}</span>`:n&&(d=l`<button
        type="button"
        class="btn"
        data-move
        aria-label=${p(i.moveToNewParcelLabel,{row:a})}
        aria-disabled=${o}
        @click=${()=>this._moveRow(e)}
      >
        ${i.moveToNewParcel}
      </button>`),l`<span class="row-actions">
      ${d}
      ${r?l`<button
            type="button"
            class="btn"
            data-remove
            aria-label=${p(i.removeFromParcelsLabel,{row:a})}
            aria-disabled=${o}
            @click=${()=>this._removeRow(e)}
          >
            ${i.removeFromParcels}
          </button>`:c}
    </span>`}_renderPossible(e){let n=this.snapshot?.merge_suggestions,r=qi(e,Nn(n,e.id),this._dayContext());if(!r.length)return c;let s=this.locale,o=this._busy?"true":"false",a=k(e);return l`<section class="possible" aria-labelledby="possible-title">
      <h3 class="section-title" id="possible-title">${i.possibleMatches}</h3>
      ${Yi(r).map((d,u)=>{let h=`possible-hint-${u}`;return l`<p class="hint" id=${h}>${d.hint}</p>
          <ul class="possible-list" aria-labelledby=${h}>
            ${d.matches.map(g=>{let m=ht(g.parcel,s);return l`<li class="possible-item" data-possible=${g.parcel.id}>
                ${this._renderCandidateLines(g.parcel,e.id)}
                <span class="possible-actions">
                  <button
                    type="button"
                    class="btn"
                    data-accept
                    aria-label=${p(i.mergeSuggestedLabel,{candidate:m,title:a})}
                    aria-describedby=${h}
                    aria-disabled=${o}
                    @click=${()=>this._acceptPossible(g)}
                  >
                    ${i.mergeSuggested}
                  </button>
                  <button
                    type="button"
                    class="btn"
                    data-dismiss
                    aria-label=${p(i.notThisOneLabel,{candidate:m,title:a})}
                    aria-describedby=${h}
                    aria-disabled=${o}
                    @click=${()=>this._dismissPossible(g)}
                  >
                    ${i.notThisOne}
                  </button>
                </span>
              </li>`})}
          </ul>`})}
    </section>`}_renderMergeNotice(e){let n=Ht(e.auto_merged?.reason),r=this._mergeWaits(e)?"true":"false",s=k(e),o=this._details?.parcel.id===e.id&&this._details.merged_items_differ,a=n?p(o?i.mergedNoticeItems:i.mergedNotice,{reason:n}):o?i.mergedNoticeNoReasonItems:i.mergedNoticeNoReason;return l`<div class="alert warning">
      <ha-icon icon="mdi:call-merge" aria-hidden="true"></ha-icon>
      <span class="grow">${a}</span>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.undoMergeLabel,{title:s})}
        aria-disabled=${r}
        @click=${this._undoMerge}
      >
        ${i.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.keepMergeLabel,{title:s})}
        aria-disabled=${r}
        @click=${this._keepMerge}
      >
        ${i.keep}
      </button>
    </div>`}_renderInferredNotice(e){let n=this._busy?"true":"false",r=k(e);return l`<div class="alert warning">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${vi(e)}</span>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.undoInferredLabel,{title:r})}
        aria-disabled=${n}
        @click=${this._undoDelivery}
      >
        ${i.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.keepInferredLabel,{title:r})}
        aria-disabled=${n}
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
        aria-label=${p(i.undoHandDeliveredLabel,{title:k(e)})}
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
        aria-label=${p(i.undoNotMineLabel,{title:k(e)})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._unarchive}
      >
        ${i.undo}
      </button>
    </div>`}_renderAwaitingNotice(e){let n=k(e),r=W(e.order_link);return l`<div class="alert" data-awaiting-number>
      <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
      <div class="grow">
        <span>${r?i.awaitingNumberNotice:i.awaitingNumberNoLinkNotice}</span>
        <div class="alert-buttons">
          ${r?l`<a
                class="btn"
                href=${r}
                target="_blank"
                rel="noopener noreferrer"
                aria-label=${`${p(i.openOrderPageLabel,{title:n})} ${i.opensInNewTab}`}
              >
                ${i.openOrderPage}<ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
              </a>`:c}
          <button
            type="button"
            class="btn"
            data-mode="number"
            aria-label=${p(i.addTrackingNumberLabel,{title:n})}
            @click=${this._addNumber}
          >
            ${i.addTrackingNumber}
          </button>
        </div>
      </div>
    </div>`}_renderAttentionNotice(e){let n=this.locale;return l`<div class="alert warning" data-attention>
      <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
      <span class="grow">${e.attention.map(r=>Ss(r,n)).join(" ")}</span>
    </div>`}_renderFacts(e){let n=this.locale,r=O(e),s=r||e.restricted?null:e.estimate,o=q(e.window_start,e.window_end,n),a=A(e),d=e.restricted?null:W(e.tracking_url),u=e.restricted?null:W(e.manage_url),h=e.restricted?null:W(e.live_url),g=e.tracking_number?.trim()??"",m=this._details?.orders??[],f=Pi(this.snapshot?.parcels??[],e),_=this._details?.parcel.id===e.id?this._details.parcel:null,w=e.has_code?_?.pickup_code??null:null,E=this._returnsOf(e),x=(Le,So)=>l`<div><dt>${Le}</dt><dd>${So}</dd></div>`,P=Si(e,n),Pe=e.restricted?null:e.return_window,pr=Ti(e,this.snapshot?.settings.today??"",n),hr=Ri(e,n),mr=_i(e),fr=gi(e);return l`<dl class="facts">
      ${x(i.status,xi(e,n))}
      ${P?x(i.delivered,P):c}
      ${Pe?x(Pe.report?i.reportBy:i.returnBy,this._returnWindowFact(Pe)):c}
      ${pr?x(i.nextAttempt,pr):c}
      ${r?x(i.expected,`${C(r.start,r.end,n,$e)}${mr?` \xB7 ${mr}`:""}`):s?x(i.expected,l`${jt(s,n,$e)}
                <p class="hint" data-estimate-reason>${Ts(s,e)}</p>`):c}
      ${o?x(i.timeWindow,o):c}
      ${E.length?x(i.returnBadge,l`<ul>
              ${E.map(Le=>this._renderReturnLink(Le))}
            </ul>`):c}
      ${a||d||!e.restricted?x(i.carrier,l`${a??(e.restricted?"":i.notKnownYet)}${d?l`<a class="link" href=${d} target="_blank" rel="noopener noreferrer">
                  ${i.trackOnline}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}${u&&u!==d?l`<a
                  class="link"
                  href=${u}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-manage
                >
                  ${i.manageDelivery}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}${h&&h!==d&&h!==u?l`<a
                  class="link"
                  href=${h}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-live
                >
                  ${i.trackLive}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}`):c}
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
          </div>`:c}
      ${f.length?x(i.packagesInShipment,l`<ul class="packages">
              ${f.map(Le=>this._renderPackage(Le,e.id))}
            </ul>`):c}
      ${e.merchant?x(i.merchant,e.merchant):c}
      ${e.seller?x(i.seller,e.seller):c}
      ${fr?x(i.parcelAppName,fr):c}
      ${this._renderOrders(e,m,x)}
      ${e.references.length?x(i.references,e.references.join(", ")):c}
      ${e.items.length?x(i.items,l`<ul>
              ${e.items.map(Le=>l`<li>${Le}</li>`)}
            </ul>`):c}
      ${e.pickup_point?x(i.pickupPoint,e.pickup_point):c}
      ${hr?x(i.collectBy,hr):c}
      ${w?x(i.pickupCode,w):c}
      ${e.restricted?c:x(i.parcelId,e.id)}
    </dl>`}_renderOrders(e,n,r){let s=this.locale,o=e.restricted?[]:e.order_links;if(!n.length&&!o.length)return e.order_numbers.length?r(i.orders,e.order_numbers.join(", ")):c;let a=n.length?n.map(u=>({number:u.number,placed:u.placed_at})):e.order_numbers.map(u=>({number:u,placed:null})),d=o.filter(u=>u.order===null);return r(i.orders,l`<ul>
        ${a.map(u=>{let h=o.find(g=>g.order===u.number);return l`<li>
            ${u.number}${u.placed?` \xB7 ${H(u.placed,s)}`:""}
            ${h?this._renderOrderLink(h,i.openOrder):c}
          </li>`})}
        ${d.map(u=>l`<li>${this._renderOrderLink(u,i.openOrders)}</li>`)}
      </ul>`)}_renderOrderLink(e,n){let r=W(e.url);return r?l`<a class="link" href=${r} target="_blank" rel="noopener noreferrer" data-order-link>
          ${n}<span class="sr-only">${e.order?` ${e.order}`:""} ${i.opensInNewTab}</span>
          <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
        </a>`:c}_renderReturnLink(e){let n=this.snapshot?.settings.today??"",r=`${mt(e,n)} \xB7 ${T(e.day,this.locale)}`;return e.restricted?l`<li>${r}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openReturn(e.id)}
      >
        ${r}
      </button>
    </li>`}_openReturn(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(ei,{detail:e})))}_renderPackage(e,n){let r=this.locale,s=e.tracking_number?.trim()||k(e),o=O(e),a=e.delivered_undated?e.delivered_timeless&&Q(e.delivered_at,r,we)||i.dateNotKnownInline:e.delivered_at?H(e.delivered_at,r):o?C(o.start,o.end,r):"",d=[V(e.status),a].filter(Boolean).join(" \xB7 ");return e.id===n?l`<li aria-current="true" tabindex="-1" data-current-package>
        <strong>${s}</strong>${d?` \xB7 ${d}`:""}
      </li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-label=${p(i.showPackage,{name:s})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._switchTo(e.id)}
      >
        ${s}</button
      >${d?` \xB7 ${d}`:""}
    </li>`}_renderTimeline(e){if(!e.length)return l`<p class="muted">${i.noTimeline}</p>`;let n=this.locale;return l`<ol class="timeline">
      ${Al(e).map(r=>{let s=r.home?bi(r.home):V(r.status),o=r.label.trim(),d=[r.undated?r.timeless&&Q(r.time,n,we)||i.dateNotKnown:H(r.time,n),Fe(r.source)].filter(Boolean).join(" \xB7 ");return l`<li style=${Z({"--dot-color":ct(r.status)})}>
          <span class="dot" aria-hidden="true"></span>
          <div class="entry-title">${s}</div>
          ${o&&o!==s?l`<div>${o}</div>`:c}
          ${d?l`<div class="entry-meta">${d}</div>`:c}
        </li>`})}
    </ol>`}_renderDateForm(){let e=this._dateForm,n=this._formError,r=(s,o,a,d=!1)=>{let u=n?.field===s;return l`<label class="field">
        <span class="field-label">${o}</span>
        <input
          type=${a}
          name=${s}
          .value=${M(e[s])}
          ?data-first=${d}
          aria-invalid=${u?"true":"false"}
          aria-describedby=${u?"date-error":c}
          @input=${this._onDateInput}
        />
      </label>`};return l`<form id="date-form" novalidate @submit=${this._saveDate}>
      <div class="form-grid">
        ${r("eta_start",i.fieldEtaStart,"date",!0)}
        ${r("eta_end",i.fieldEtaEnd,"date")}
        ${r("window_start",i.fieldWindowStart,"time")}
        ${r("window_end",i.fieldWindowEnd,"time")}
      </div>
      ${n?l`<div class="alert error" id="date-error" role="alert">
            <span class="grow">${n.message}</span>
          </div>`:c}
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
          .value=${M(this._numberForm)}
          aria-invalid=${e?"true":"false"}
          aria-describedby=${e?"number-error number-hint":"number-hint"}
          @input=${this._onNumberInput}
        />
      </label>
      <p class="hint" id="number-hint">${i.addTrackingNumberHint}</p>
      ${e?l`<div class="alert error" id="number-error" role="alert">
            <span class="grow">${e}</span>
          </div>`:c}
    </form>`}_renderMerge(e){let{pool:n,shown:r,target:s}=this._mergeChoice(e),o=n.likely.length+n.older.length;if(!o)return l`<p class="empty">${i.noMergeCandidates}</p>`;let a=this._mergeQuery.trim()!=="",d=o>Rl,u=this._mergeOlder&&!a?n.likely.length:-1,h=!a&&!this._mergeOlder&&n.older.length>0,g=pt(e,this.locale);return l`<p id="merge-intro">${i.mergeIntro}</p>
      ${g?l`<p class="hint" id="merge-evidence" data-amazon-tracking>${g}</p>`:c}
      ${d?l`<label class="field">
            <span class="field-label">${i.mergeSearch}</span>
            <input
              type="search"
              data-first
              autocomplete="off"
              placeholder=${i.mergeSearchPlaceholder}
              .value=${M(this._mergeQuery)}
              @input=${this._onMergeQuery}
            />
          </label>`:c}
      <fieldset class="merge-list" aria-describedby=${g?"merge-intro merge-evidence":"merge-intro"}>
        <legend class="sr-only">${i.mergeChoose}</legend>
        ${r.map((m,f)=>this._renderCandidate(m,e.id,{checked:m.id===s,first:!d&&f===0,olderFirst:f===u}))}
        ${a&&!r.length?l`<p class="empty">${i.mergeNoMatch}</p>`:c}
      </fieldset>
      ${h?l`<button
            type="button"
            class="link-btn"
            ?data-first=${!d&&!r.length}
            @click=${this._showOlderMerge}
          >
            ${p(i.mergeShowOlder,{count:String(n.older.length)})}
          </button>`:c}
      ${this._mergeHint&&!s?l`<p class="hint merge-hint" role="alert">${i.mergeChooseFirst}</p>`:c}`}_renderCandidate(e,n,r){return l`<label class="merge-option">
      <input
        type="radio"
        name="merge-target"
        value=${e.id}
        .checked=${M(r.checked)}
        ?data-first=${r.first}
        ?data-older-first=${r.olderFirst}
        @change=${this._onMergeTarget}
      />
      ${this._renderCandidateLines(e,n)}
    </label>`}_renderCandidateLines(e,n){let r=Qe(e,this.locale),s=r.items?null:us(Vi(this.snapshot?.merge_suggestions,e.id,n)),o=pt(e,this.locale),a=ji(e.id,this._ruledOut(n),this._pointsElsewhere(n));return l`<span class="merge-lines">
      <span class="merge-line"><strong>${r.title}</strong> · ${r.when}</span>
      ${a==="ruled_out"?l`<span class="merge-line ruled-out" data-ruled-out>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${i.amazonRulesOut}</span>
          </span>`:c}
      ${a==="elsewhere"?l`<span class="merge-line ruled-out" data-points-elsewhere>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${i.amazonPointsElsewhere}</span>
          </span>`:c}
      <span class="merge-line muted">${r.carrier}</span>
      ${o?l`<span class="merge-line muted" data-amazon-tracking>${o}</span>`:c}
      ${r.emails?l`<span class="merge-line muted">${r.emails}</span>`:c}
      <span class="merge-line items ${r.items?"":"muted"}">
        ${r.items??r.noItems}
      </span>
      ${s?l`<span class="merge-line items" data-also>${s}</span>`:c}
    </span>`}_dayContext(){let e=this.snapshot?.settings;return{today:e?.today??"",timeZone:e?.time_zone??Intl.DateTimeFormat().resolvedOptions().timeZone}}_renderSplit(){return l`<fieldset aria-describedby="split-hint">
        <legend>${i.splitIntro}</legend>
        <div class="split-list">
          ${this._splitRows.map((e,n)=>l`<label class="check-row split-row">
              <input
                type="checkbox"
                .value=${e.lead}
                .checked=${M(this._splitSelection.includes(e.lead))}
                ?data-first=${n===0}
                @change=${this._onSplitChange}
              />
              <span class="origin-body">${this._renderOriginBody(e,!0)}</span>
            </label>`)}
        </div>
      </fieldset>
      <p class="hint" id="split-hint">${i.splitHint}</p>`}_renderActions(e){let n=this._busy?"true":"false",r=l`<button type="button" class="btn" data-cancel @click=${this._backToView}>
      ${i.cancel}
    </button>`;switch(this._mode){case"date":case"number":return l`<div class="dialog-actions">
          ${r}
          <button
            type="submit"
            form=${`${this._mode}-form`}
            class="btn primary"
            aria-disabled=${n}
          >
            ${i.save}
          </button>
        </div>`;case"merge":{let{pool:s,target:o}=this._mergeChoice(e);return l`<div class="dialog-actions">
          ${r}
          ${s.likely.length+s.older.length?l`<button
                type="button"
                class="btn primary"
                aria-disabled=${this._busy||!o?"true":"false"}
                @click=${this._merge}
              >
                ${i.mergeConfirm}
              </button>`:c}
        </div>`}case"split":{let s=Rn(this._splitChosen,this._splitRows.length);return l`<div class="dialog-actions">
          ${r}
          <button
            type="button"
            class="btn primary"
            aria-disabled=${this._busy||!s?"true":"false"}
            @click=${this._split}
          >
            ${i.splitConfirm}
          </button>
        </div>`}case"archive":return l`<div class="dialog-actions">
          ${r}
          <button
            type="button"
            class="btn primary danger"
            aria-disabled=${n}
            @click=${this._archive}
          >
            ${i.archive}
          </button>
        </div>`;default:{let s=this._splitRows.length>=2;return l`<div class="dialog-actions" role="group" aria-label=${i.actions}>
          <button type="button" class="btn" data-mode="date" @click=${this._editDate}>
            ${i.editDate}
          </button>
          ${Ms(e,this.snapshot?.settings.user_is_admin===!0)?l`<button
                type="button"
                class="btn"
                data-check-again
                title=${i.checkAgainHint}
                aria-disabled=${n}
                @click=${this._checkAgain}
              >
                ${this._checking?i.checkingAgain:i.checkAgain}
              </button>`:c}
          <button type="button" class="btn" data-mode="merge" @click=${this._startMerge}>
            ${i.mergeWith}
          </button>
          ${s?l`<button type="button" class="btn" data-mode="split" @click=${this._startSplit}>
                ${i.split}
              </button>`:c}
          ${e.archived?c:l`<button
                type="button"
                class="btn danger"
                data-mode="archive"
                @click=${this._startArchive}
              >
                ${i.archive}
              </button>`}
          ${He(e.status)?l`<span class="spacer"></span>
                <button
                  type="button"
                  class="btn"
                  aria-disabled=${n}
                  @click=${this._markDelivered}
                >
                  <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${i.markDelivered}
                </button>`:c}
        </div>`}}}_setMode(e){this._mode=e,this._error=null,this._formError=null,this.focusAfterRender(e==="archive"?"[data-cancel]":"[data-first], [data-cancel]")}_backToView(){let e=this._mode;this._mode="view",this._error=null,this._formError=null,this._resetNumber(),this.focusAfterRender(`[data-mode="${e}"]`)}_editDate(){let e=this._parcel;this._dateForm=e?oi(e):Vs,this._setMode("date")}_addNumber(){this._resetNumber(),this._setMode("number")}_startMerge(){this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._setMode("merge")}_startSplit(){this._splitSelection=[],this._setMode("split")}_startArchive(){this._setMode("archive")}_parcelService(e,n,r,s){let o=this.hass,a=this._parcel;!o||!a||this.runAction(()=>X(o,e,{parcel_id:a.id,...n}),r,s)}_confirm(){this._parcelService("update",{confirm:!0})}_mergeWaits(e){return this._busy||this._settledMerge!==null&&this._settledMerge===qn(e)}_undoMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let n=qn(e);this._originNotice=null,this._parcelService("undo_merge",{},()=>{this._settledMerge=n,this._originNotice={text:i.mergeUndoneNotice,undo:null,show:null}})}_keepMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let n=qn(e);this._parcelService("update",{confirm_merge:!0},()=>{this._settledMerge=n})}_unarchive(){this._parcelService("unarchive",{})}_undoDelivery(){this._parcelService("undo_delivery",{})}_keepInferred(){this._parcelService("update",{confirm_delivery:!0})}_markDelivered(){this._parcelService("mark_delivered",{})}async _checkAgain(){let e=this.hass,n=this._parcel;if(!e||!n||this._busy)return;let r=++this._checkRun,s=Kn(null);this._checkStatus=null,this._checking=!0,await this.runAction(async()=>{let o=await j(e,"parcel/check_again",{parcel_id:n.id});s=Kn(o)},()=>{let o=this.snapshot?.settings;this._checkStatus=Ns(s,{enabled:o?.ai_enabled===!0,mode:o?.ai_mode??"off"})}),r===this._checkRun&&(this._checking=!1)}_dismissCheckStatus(){this._checkStatus=null}_archive(){this._parcelService("archive",{},()=>this.closeDialog())}_onPrivateClick(e){this._busy&&e.preventDefault()}_returnWindowFact(e){let n=this.snapshot?.settings.today??"",r=n?G(n,e.last_day):null,s=r===null?"":r<=0?i.returnLastDay:r===1?i.returnOneDayLeft:p(i.returnDaysLeft,{count:String(r)}),o=e.report?i.reportTypicalHint:i.returnTypicalHint;return l`${T(e.last_day,this.locale,$e)}${s?` \xB7 ${s}`:""}${e.typical?l`<p class="hint" data-return-hint>${o}</p>`:c}`}_toggleReminder(e){let n=e.currentTarget.checked,r=this.hass,s=this._parcel;!r||!s||this._busy||(this._pendingReminder=n,this.runAction(async()=>{try{await X(r,"update",{parcel_id:s.id,return_reminder:n})}catch(o){throw this._pendingReminder=null,o}}))}_togglePrivate(e){let n=e.currentTarget.checked,r=this.hass,s=this._parcel;!r||!s||this._busy||(this._pendingPrivate=n,this.runAction(async()=>{try{await X(r,"update",{parcel_id:s.id,private:n})}catch(o){throw this._pendingPrivate=null,o}}))}_onDateInput(e){let n=e.currentTarget,r=n.name;this._dateForm={...this._dateForm,[r]:n.value},this._formError=null}_saveDate(e){e.preventDefault();let n=this._parcel;if(!n||this._busy)return;let r=this._dateForm,s=Ot(r);if(s){this._formError=s,this.focusAfterRender(`[name="${s.field}"]`);return}let o=ai(n.id,r);this._parcelService("update",o,()=>this._backToView())}_onNumberInput(e){let n=e.currentTarget;n.value!==this._numberForm&&(this._numberError=null),this._numberForm=n.value}_saveNumber(e){if(e.preventDefault(),!this._parcel||this._busy)return;let n=this._numberForm.trim(),r=si(n);if(this._numberError=r,r){this.focusAfterRender('[name="tracking_number"]');return}this._parcelService("update",{tracking_number:n},()=>this._numberSaved(),s=>{this._numberError=s,this.focusAfterRender('[name="tracking_number"]')})}_numberSaved(){this._mode="view",this._resetNumber(),this.focusAfterRender('[data-mode="date"]')}_mergePool(e){let n=this.snapshot;if(!n)return{likely:[],older:[]};let r=new Set([...this._ruledOut(e.id),...this._pointsElsewhere(e.id)]);return Wi(n.parcels,e,this._dayContext(),r)}_ruledOut(e){let n=this._details;return new Set(n?.parcel.id===e?n.contradicted:[])}_pointsElsewhere(e){let n=this._details;return new Set(n?.parcel.id===e?n.elsewhere:[])}_mergeChoice(e){let n=this._mergePool(e),r=this._mergeQuery.trim(),s=n.likely;r?s=Ki([...n.likely,...n.older],r):this._mergeOlder&&(s=[...n.likely,...n.older]);let o=s.some(a=>a.id===this._mergeTarget)?this._mergeTarget:"";return{pool:n,shown:s,target:o}}_onMergeTarget(e){this._mergeTarget=e.currentTarget.value,this._mergeHint=!1}_onMergeQuery(e){this._mergeQuery=e.currentTarget.value}_showOlderMerge(){this._mergeOlder=!0,this.focusAfterRender("[data-older-first]")}_acceptPossible(e){let n=this.hass;if(!n)return;let r=null;this.runAction(async()=>{let s=await j(n,"suggestion/accept",{suggestion_id:e.suggestionId,parcel_id:e.candidateId});r=typeof s?.parcel_id=="string"?s.parcel_id:null},()=>{r!==null&&r!==this._parcelId&&(this._parcelId=r,this._details=null,this._loadError=null,this._load()),this.focusAfterRender("[data-autofocus]")})}_dismissPossible(e){let n=this.hass;n&&this.runAction(()=>j(n,"suggestion/dismiss",{suggestion_id:e.suggestionId,parcel_id:e.candidateId}),()=>{this.focusAfterRender("[data-autofocus]")})}_merge(){let e=this.hass,n=this._parcel;if(!e||!n)return;let{target:r}=this._mergeChoice(n);if(!r){this._mergeHint=!0,this.focusAfterRender('input[name="merge-target"]');return}this.runAction(()=>X(e,"merge",{parcel_ids:[n.id,r]}),()=>this._backToView())}_onSplitChange(e){let n=e.currentTarget,r=this._splitSelection.filter(s=>s!==n.value);this._splitSelection=n.checked?[...r,n.value]:r}_split(){let e=this._splitRows,n=this._splitChosen;Rn(n,e.length)&&this._parcelService("split",{origins:Ks(e,n)},()=>this._backToView())}_onOriginsToggle(e){this._originsOpen=e.currentTarget.open}_toggleFold(e){let n=new Set(this._openFolds);n.delete(e)||n.add(e),this._openFolds=n}_dismissOriginNotice(){this._originNotice=null}_showParcel(e){e!==null&&this._switchTo(e)}async _focusOrigins(){if(await this.updateComplete,!this.isOpen)return;let e=this.renderRoot.querySelector("dialog [data-origins-summary]");e?e.focus():this.focusInDialog("[data-autofocus]")}_moveRow(e){let n=this.hass,r=this._parcel;if(!n||!r||this._busy)return;let s=r.id,o=null;this._originNotice=null,this.runAction(async()=>{o=await zr(n,"split",{parcel_id:s,origins:e.ids})},()=>{let a=o;this._originNotice={text:i.movedNotice,undo:a===null?null:()=>this._moveBack(s,a),show:a},this._load(),this._focusOrigins()})}_moveBack(e,n){let r=this.hass;!r||this._busy||this.runAction(()=>X(r,"merge",{parcel_ids:[e,n]}),()=>{this._originNotice={text:i.movedBackNotice,undo:null,show:null},this._load(),this._focusOrigins()})}_removeRow(e){let n=this.hass,r=this._parcel;if(!n||!r||this._busy)return;let s=r.id,o=null,a=!0;this._originNotice=null,this.runAction(async()=>{let d=await j(n,"origin/remove",{parcel_id:s,origin_id:e.lead});o=typeof d?.filtered_id=="string"?d.filtered_id:null,a=typeof d?.parcel_id=="string"},()=>{let d=o;this._originNotice={text:a?i.removedNotice:i.removedGoneNotice,undo:d===null?null:()=>this._restoreRow(d,s),show:null},a&&this._load(),this._focusOrigins()})}_restoreRow(e,n){let r=this.hass;if(!r||this._busy)return;let s=null,o=[];this.runAction(async()=>{let a=await j(r,"review/restore",{filtered_id:e});s=typeof a?.review_id=="string"?a.review_id:null;let d=a?.parcel_ids;o=Array.isArray(d)?d.filter(u=>typeof u=="string"):[]},()=>{let a=this._parcelId===n&&!this.snapshot?.parcels.some(u=>u.id===n),d=qs({review:s,parcels:o},n,a);d.follow!==null&&(this._parcelId=d.follow,this._details=null,this._loadError=null),this._originNotice={text:Tl[d.notice],undo:null,show:d.show},this._load(),this._focusOrigins()})}async _copy(e){let n=e.currentTarget,r=this._parcel?.tracking_number?.trim();if(!r)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(r),this._copyState="copied";return}catch{}let s=this.renderRoot.querySelector("#tracking-number");s?.focus(),s?.select();let o=!1;try{o=document.execCommand("copy")}catch{o=!1}this._copyState=o?"copied":"failed",o&&n.focus()}};D("parcels-details-dialog",Vn);var Yn=["all","active","recent","attention","completed"],Xt={all:i.filterAll,active:i.filterActive,recent:i.filterRecent,attention:i.filterAttention,completed:i.filterCompleted},Ys={recent:i.filterRecentHint,attention:i.filterAttentionHint},Jt="parcels-filter",en="parcels-filter-changed";function Qn(t){return typeof t=="string"&&Yn.includes(t)}function Qs(){try{return globalThis.localStorage??null}catch{return null}}function tn(t=Qs()){try{let e=t?.getItem(Jt);return Qn(e)?e:"all"}catch{return"all"}}function Zs(t,e=Qs(),n=globalThis.window??null){try{e?.setItem(Jt,t)}catch{}n?.dispatchEvent(new CustomEvent(en,{detail:t}))}function El(t,{today:e,timeZone:n}){let r=me(e),s=J(r,6),o=d=>d!==null&&v(d,r)>=0&&v(d,s)<=0;if(o(I(t.status_time,n))||o(I(t.delivered_at,n))||fe(t,{today:e,timeZone:n})?.kind==="late")return!0;let a=O(t);return a!==null&&v(a.start,s)<=0&&v(a.end,r)>=0}function Xs(t,e,n){switch(e){case"active":return He(t.status)&&!t.not_mine;case"attention":return!t.not_mine&&Gt(t,n);case"completed":return!He(t.status);case"recent":return El(t,n);default:return!0}}function Js(t,e,{today:n}){switch(e){case"active":return!Se(t,n);case"completed":return Se(t,n);case"attention":return!1;case"recent":{let r=me(n);return v(t.day,r)>=0&&v(t.day,J(r,6))<=0}default:return!0}}var Zn=class extends le{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_returnId:{state:!0},_mode:{state:!0}};static styles=[F,ye,R`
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
    `];constructor(){super(),this.snapshot=null,this.locale=Ge(void 0),this._returnId=null,this._mode="view"}async open(e,n=null){this._returnId=e,this._mode="view",await this.showDialog(n)}dialogClosed(){this._returnId=null,this._mode="view"}canLightDismiss(){return this._mode==="view"&&!this._busy}get _return(){let e=this._returnId;return e===null?null:this.snapshot?.returns.find(n=>n.id===e)??null}renderContent(){let e=this._return,n=this.snapshot?.settings.today??"";return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?se(e):i.returnDetails}
          </h2>
          ${e?this._renderBadges(e,n):c}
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
          </div>`:c}
      ${e?this._renderActions(e,n):c}
    `}_renderBadges(e,n){return l`<div class="dialog-badges">
      <span class="badge return">
        <ha-icon icon=${Ze} aria-hidden="true"></ha-icon>${mt(e,n)}
      </span>
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${i.private}
          </span>`:c}
      ${e.archived?l`<span class="badge">${i.archived}</span>`:c}
    </div>`}_renderBody(e){return e?this._mode==="remove"?l`<p>${i.removeReturnQuestion}</p>`:l`<p class="hint">${i.returnHint}</p>
      ${this._renderFacts(e)}`:l`<p class="empty">${i.returnNotFound}</p>`}_renderFacts(e){let n=this.locale,r=(h,g)=>l`<div><dt>${h}</dt><dd>${g}</dd></div>`,s=Bn(e.pickup_rule),o=e.restricted?null:A(e),a=e.restricted?null:W(e.tracking_url),d=e.tracking_number?.trim()??"",u=this._parcels(e);return l`<dl class="facts">
      ${e.pickup?r(i.pickup,l`${T(e.pickup,n)}${s?l`<div class="hint">${s}</div>`:c}`):c}
      ${e.picked_up?r(i.returnPickedUpAt,H(e.picked_up,n)):c}
      ${e.started?r(i.returnStartedDay,H(e.started,n)):c}
      ${o||a?r(i.returnCarrier,l`${o??""}${a?l`<a class="link" href=${a} target="_blank" rel="noopener noreferrer">
                  ${i.trackOnline}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}`):c}
      ${d?r(i.trackingNumber,d):c}
      ${e.order_numbers.length?r(i.orders,e.order_numbers.join(", ")):c}
      ${e.items.length?r(i.items,l`<ul>
              ${e.items.map(h=>l`<li>${h}</li>`)}
            </ul>`):c}
      ${u.length?r(i.returnSentBackFrom,l`<ul>
              ${u.map(h=>this._renderParcel(h))}
            </ul>`):c}
      ${e.emails.length?r(i.returnEmails,this._renderEmails(e)):c}
      ${e.restricted?c:r(i.returnId,e.id)}
    </dl>`}_parcels(e){let n=this.snapshot?.parcels??[];return e.parcel_ids.flatMap(r=>n.find(s=>s.id===r)??[])}_renderParcel(e){let n=k(e),r=e.delivered_undated?e.delivered_timeless&&Q(e.delivered_at,this.locale,we)||i.dateNotKnownInline:e.delivered_at?H(e.delivered_at,this.locale):"",s=[V(e.status),r].filter(Boolean).join(" \xB7 ");return e.restricted?l`<li>${n} · ${s}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-label=${p(i.showParcel,{name:n})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openParcel(e.id)}
      >
        ${n}</button
      > · ${s}
    </li>`}_renderEmails(e){let n=this.locale;return l`<ul class="emails">
      ${e.emails.map(r=>{let s=r.label.trim(),o=[r.time?H(r.time,n):"",Fe(r.source)].filter(Boolean).join(" \xB7 ");return l`<li>
          ${s?l`<div>${s}</div>`:c}
          <div class="entry-meta">${o}</div>
        </li>`})}
    </ul>`}_renderActions(e,n){let r=this._busy?"true":"false",s=!e.restricted&&this.snapshot?.settings.user_is_admin===!0;if(this._mode==="remove"&&s)return l`<div class="dialog-actions">
        <button type="button" class="btn" data-cancel @click=${this._backToView}>
          ${i.cancel}
        </button>
        <button
          type="button"
          class="btn primary danger"
          aria-disabled=${r}
          @click=${this._remove}
        >
          ${i.removeReturn}
        </button>
      </div>`;let o=ms(e,n),a=fs(e,n);return!s&&!o&&!a?c:l`<div class="dialog-actions" role="group" aria-label=${i.actions}>
      ${s?l`<button type="button" class="btn danger" data-mode="remove" @click=${this._startRemove}>
            ${i.removeReturn}
          </button>`:c}
      <span class="spacer"></span>
      ${a?l`<button
            type="button"
            class="btn"
            aria-label=${p(i.undoPickedUpLabel,{title:se(e)})}
            aria-disabled=${r}
            @click=${()=>this._markPickedUp(!1)}
          >
            ${i.undo}
          </button>`:c}
      ${o?l`<button
            type="button"
            class="btn primary"
            aria-disabled=${r}
            @click=${()=>this._markPickedUp(!0)}
          >
            <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${i.markPickedUp}
          </button>`:c}
    </div>`}_markPickedUp(e){let n=this.hass,r=this._return;if(!n||!r)return;let s=e?"mark_return_picked_up":"undo_return_picked_up";this.runAction(()=>X(n,s,{return_id:r.id}))}_startRemove(){this._mode="remove",this._error=null,this.focusAfterRender("[data-cancel]")}_backToView(){this._mode="view",this._error=null,this.focusAfterRender('[data-mode="remove"]')}_remove(){let e=this.hass,n=this._return;!e||!n||this.runAction(()=>j(e,"return/remove",{return_id:n.id}),()=>this.closeDialog())}_openParcel(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(Jr,{detail:e})))}};D("parcels-return-dialog",Zn);function nn(t,e,n){let r=t.get(e);return r==="pending"||r!==void 0&&r===n}function rn(t,e,n){if(!e.size)return t;let r=t.filter(s=>!nn(e,s.id,n));return r.length===t.length?t:r}function Xn(t,e){let n=new Map(t);for(let r of e)n.set(r,"pending");return n}function Jn(t,e){let n=new Map(t);for(let r of e)n.delete(r);return n}function er(t,e,n,r){let s=new Map(t);for(let o of e)n&&r(o)?s.set(o,n):s.delete(o);return s}function to(t,e){let n=null;for(let[r,s]of t)s!=="pending"&&s!==e&&(n??=new Map(t),n.delete(r));return n??t}function no(t,e){if(t<=0)return null;let n=t===1?i.aiQueueOne:p(i.aiQueueMany,{count:t});if(e===null)return n;let r=Math.max(1,Math.round(e/60));return r<120?p(i.aiQueueMinutes,{queue:n,minutes:r}):p(i.aiQueueHours,{queue:n,hours:Math.round(r/60)})}function et(t,e,n){return t<=0?null:t===1?e:p(n,{count:t})}function ro(t){let e=[et(t.added,i.trustAddedOne,i.trustAddedMany),et(t.rechecking,i.trustRecheckOne,i.trustRecheckMany),et(t.kept,i.trustKeptOne,i.trustKeptMany)].filter(n=>n!==null);return e.length?p(i.trustDoneWith,{domain:t.domain,parts:e.join(", ")}):p(i.trustDone,{domain:t.domain})}var eo=3;function Cl(t){return t.length<2?t[0]??"":p(i.listAnd,{list:t.slice(0,-1).join(", "),last:t.at(-1)??""})}function io(t){if(t.count<=0)return null;let e=t.count===1?i.unreadOne:p(i.unreadMany,{count:t.count});if(!t.senders.length)return`${e}.`;let n=t.senders.slice(0,eo),r=t.unnamed===1?i.unreadUnknownOne:i.unreadUnknownMany,s=t.senders.length>eo?[...n,i.unreadOthers]:t.unnamed>0?[...n,r]:n;return p(i.unreadFrom,{unread:e,senders:Cl(s)})}function so(t){let e=[et(t.read,i.retryReadOne,i.retryReadMany),et(t.failed,i.retryFailedOne,i.retryFailedMany),et(t.gone,i.retryGoneOne,i.retryGoneMany)].filter(n=>n!==null);return e.length?p(i.retryDoneWith,{parts:e.join(", ")}):i.retryNothing}function oo(t){let e=[[i.checkHeaders,String(t.headers)]];return t.servers.length&&e.push([i.checkServers,t.servers.map(n=>n||i.checkNoServer).join(", ")]),t.originals>0&&e.push([i.checkOriginals,String(t.originals)]),t.used===null?(e.push([i.checkUsed,i.checkUsedNone]),e):(e.push([i.checkUsed,p(i.checkUsedHeader,{n:t.used+1})],["DKIM",t.dkim||i.checkNoResult],["DMARC",t.dmarc||i.checkNoResult],["SPF",t.spf||i.checkNoResult]),e)}function ao(t){let e=t.subject.trim();return e||(t.removed?i.removedFromParcel:i.noSubject)}var sn="parcels-show-review";function lo(t=globalThis.window??null){if(!t)return!1;let e=new CustomEvent(sn,{cancelable:!0});return t.dispatchEvent(e),e.defaultPrevented}var on="parcels-review-done";function co(t,e=globalThis.window??null){if(!e)return!1;let n=t.parcels.length?[t,{...t,parcels:[]}]:[t];for(let r of n){let s=new CustomEvent(on,{detail:r,cancelable:!0});if(e.dispatchEvent(s),s.defaultPrevented)return!0}return!1}function uo(t){return t.review.length+t.merge_suggestions.length+(t.unread_emails.count>0?1:0)}var Pl="parcels/subscribe",po=[2e3,1e4,3e4,6e4,3e5],an=new Map,Ll=0;function mo(t,e){try{t(e)}catch(n){console.error(n)}}function ho(t,e){t.state=e;for(let n of[...t.listeners.values()])mo(n,e)}function fo(t){try{t().catch(()=>{})}catch{}}function dn(t){t.retryTimer!==void 0&&(clearTimeout(t.retryTimer),t.retryTimer=void 0)}function ln(t){t.connection.removeEventListener("ready",t.onReady),t.connection.removeEventListener("disconnected",t.onDisconnected)}function Il(t){dn(t);let e=po[Math.min(t.retries,po.length-1)]??3e5;t.retries+=1,t.retryTimer=setTimeout(()=>{t.retryTimer=void 0,tr(t)},e)}function tr(t){if(t.released||t.unsubscribe||t.pending||t.listeners.size===0)return;dn(t);let e=++t.attempt,n=t.epoch,r=()=>!t.released&&t.attempt===e;t.pending=!0;let s;try{s=t.connection.subscribeMessage(o=>{r()&&(t.retries=0,ho(t,{snapshot:Us(o),error:null}))},{type:Pl},{resubscribe:!1})}catch(o){s=Promise.reject(o)}s.then(o=>{if(r()){t.pending=!1,t.unsubscribe=o;return}t.epoch===n&&fo(o),t.released&&t.attempt===e+1&&(t.pending=!1,ln(t))},o=>{r()?(t.pending=!1,ho(t,{snapshot:t.state.snapshot,error:ne(o)}),Il(t)):t.released&&t.attempt===e+1&&(t.pending=!1,ln(t))})}function Ol(t,e){if(!t.listeners.delete(e)||t.listeners.size>0)return;t.released=!0,t.attempt+=1,dn(t),an.get(t.connection)===t&&an.delete(t.connection);let n=t.unsubscribe;t.unsubscribe=null,n&&fo(n),t.pending||ln(t)}function Ml(t){let e={connection:t,listeners:new Map,state:{snapshot:null,error:null},epoch:0,attempt:0,unsubscribe:null,pending:!1,released:!1,retries:0,retryTimer:void 0,onReady:()=>{e.released||e.unsubscribe||(e.pending=!1,e.retries=0,tr(e))},onDisconnected:()=>{e.epoch+=1,e.attempt+=1,e.unsubscribe=null,e.pending=!1,dn(e),e.released&&ln(e)}};return e}function go(t,e){let n=++Ll,r=an.get(t);r?(r.listeners.set(n,e),(r.state.snapshot||r.state.error)&&mo(e,r.state)):(r=Ml(t),an.set(t,r),r.listeners.set(n,e),t.addEventListener("ready",r.onReady),t.addEventListener("disconnected",r.onDisconnected),tr(r));let s=r,o=!0;return()=>{o&&(o=!1,Ol(s,n))}}var cn=class{snapshot=null;error=null;_host;_connection=null;_unsubscribe=null;_hostConnected=!1;constructor(e){this._host=e,e.addController(this)}setConnection(e){e!==this._connection&&(this._release(),this._connection=e,this.snapshot=null,this.error=null,this._hostConnected&&this._subscribe(),this._host.requestUpdate())}hostConnected(){this._hostConnected=!0,this._subscribe()}hostDisconnected(){this._hostConnected=!1,this._release()}_subscribe(){!this._connection||this._unsubscribe||(this._unsubscribe=go(this._connection,e=>{this.snapshot=e.snapshot??this.snapshot,this.error=e.error,this._host.requestUpdate()}))}_release(){let e=this._unsubscribe;this._unsubscribe=null,e?.()}};var gt=class extends oe{static properties={_actionError:{state:!0}};_snapshots=new cn(this);_hass=void 0;_hassKey=null;_locale=null;_localeKey="";constructor(){super(),this._actionError=null}get hass(){return this._hass}set hass(e){this._hass=e,this._snapshots.setConnection(e?.connection??null),this.toggleAttribute("dark",e?.themes?.darkMode===!0);let n=JSON.stringify([e?.language,e?.locale?.language,e?.locale?.time_format,e?.locale?.time_zone,e?.config?.time_zone,e?.user?.is_admin,e?.themes?.darkMode]);n!==this._hassKey&&(this._hassKey=n,this.requestUpdate()),this.hassChanged()}hassChanged(){}get snapshot(){return this._snapshots.snapshot}get locale(){let e=this._snapshots.snapshot?.settings.time_zone,n=`${this._hassKey??""}|${e??""}`;return(!this._locale||n!==this._localeKey)&&(this._locale=Ge(this._hass,e),this._localeKey=n),this._locale}async callService(e,n,r){let s=this._hass;if(!s)return!1;this._actionError=null;try{return await X(s,e,n),!0}catch(o){return this._actionError=p(r,{message:ne(o)}),!1}}renderBanners(){let{snapshot:e,error:n}=this._snapshots;return!n&&!this._actionError?c:l`<div class="banners">
      ${n?l`<div class="alert ${e?"warning":"error"}" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              ${p(e?i.refreshError:i.loadError,{message:n})}
            </span>
          </div>`:c}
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
          </div>`:c}
    </div>`}renderLoading(){return this._snapshots.error?c:l`<p class="empty" role="status">${i.loading}</p>`}showActionError(e){this._actionError=e}keepFocus(e){this.updateComplete.then(()=>{!this.shadowRoot?.activeElement&&tt()&&e()?.focus()})}_dismissActionError(){this._actionError=null,this.keepFocus(()=>this.messageFocusTarget())}},Ae=class extends gt{static properties={_busyParcels:{state:!0},_filter:{state:!0},_announcement:{state:!0}};_focusedParcel=null;_focusedReturn=null;constructor(){super(),this._busyParcels=new Set,this._filter=tn(),this._announcement=""}setAppearance(e){e==="plain"?this.setAttribute("appearance","plain"):this.removeAttribute("appearance")}connectedCallback(){super.connectedCallback(),this._filter=tn(),window.addEventListener(en,this._onFilterEvent),window.addEventListener("storage",this._onStorage),window.addEventListener("location-changed",this._onLocationChanged),window.addEventListener("popstate",this._onLocationChanged),window.addEventListener(on,this._onReviewDone)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(en,this._onFilterEvent),window.removeEventListener("storage",this._onStorage),window.removeEventListener("location-changed",this._onLocationChanged),window.removeEventListener("popstate",this._onLocationChanged),window.removeEventListener(on,this._onReviewDone)}setFilter(e){this._filter=e,Zs(e)}filterParcels(e,n){let r=this._filter;if(r==="all")return n;let s={today:e.settings.today,timeZone:e.settings.time_zone};return n.filter(o=>Xs(o,r,s))}filterReturns(e,n){let r=this._filter;if(r==="all")return n;let s={today:e.settings.today};return n.filter(o=>Js(o,r,s))}_candidates=null;possiblyFor(e){let n=this.snapshot;if(!n)return null;this._candidates?.snapshot!==n&&(this._candidates={snapshot:n,map:Gi(n.merge_suggestions)});let r=this._candidates.map,s=new Set(e.map(a=>a.id)),o=new Map;for(let a of e)for(let d of r.get(a.id)??[])s.has(d.id)||o.set(d.id,d);return o.size?ds([...o.values()]):null}_onFilterEvent=e=>{let n=e.detail;Qn(n)&&(this._filter=n)};_onStorage=e=>{(e.key===null||e.key===Jt)&&(this._filter=tn())};_onLocationChanged=()=>{this._openLinked()};_openLinked(){let e=this.snapshot;if(!e||!this.isConnected)return;let{pathname:n,search:r,hash:s}=window.location,o=Is(r);if(o===r)return;window.history.replaceState(window.history.state,"",`${n}${o}${s}`);let a=Ls(r);if(a?.kind==="parcel"){let d=e.parcels.find(u=>u.id===a.id);d&&this.openDetails(d,null)}else if(a?.kind==="return"){let d=e.returns.find(u=>u.id===a.id);d&&this.openReturn(d,null)}}willUpdate(e){super.willUpdate(e);let n=this.shadowRoot?.activeElement,r=n instanceof HTMLElement?n.closest(".chip"):null,s=n instanceof HTMLElement?n.closest("[data-not-mine]"):null;this._focusedParcel=r?.dataset.parcelId??s?.dataset.notMine??null,this._focusedReturn=r?.dataset.returnId??null}updated(e){super.updated(e),this._restoreFocus(),this._openLinked()}_restoreFocus(){let e=this._focusedParcel,n=this._focusedReturn;if(this._focusedParcel=null,this._focusedReturn=null,this.shadowRoot?.activeElement||!tt())return;let r=e!==null?qt(e):n!==null?jn(n):null;r&&this.renderRoot.querySelector(r)?.focus()}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback], button.chip-main")}messageFocusTarget(){return this.renderRoot.querySelector("h2.title")??this.focusFallback()}_onReviewDone=e=>{let n=e.detail;if(e.defaultPrevented||this.hidden||!this.isConnected||!this.snapshot||!n)return;let r=null;if(n.parcels.length){for(let s of n.parcels)if(r=this.renderRoot.querySelector(qt(s)),r)break}else r=this.renderRoot.querySelector("h2.title")??this.focusFallback();r&&(r.focus(),this.shadowRoot?.activeElement===r&&(e.preventDefault(),n.message&&this.announce(n.message)))};announce(e){this._announcement="",this.updateComplete.then(()=>{this._announcement=e})}renderAnnouncement(){return l`<div class="sr-only" role="status">${this._announcement}</div>`}openDetails=(e,n,r={})=>{this.renderRoot.querySelector("parcels-details-dialog")?.open(e.id,()=>{(n?.isConnected?n:this.renderRoot.querySelector(qt(e.id))??this.focusFallback())?.focus()},r)};addNumber=(e,n)=>{this.openDetails(e,n,{mode:"number"})};openReturn=(e,n)=>{this.renderRoot.querySelector("parcels-return-dialog")?.open(e.id,()=>{(n?.isConnected?n:this.renderRoot.querySelector(jn(e.id))??this.focusFallback())?.focus()})};undoMerge=e=>{this._parcelAction(e.id,"undo_merge",{parcel_id:e.id},i.undoFailed)};keepMerge=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_merge:!0},i.keepFailed)};undoInferred=e=>{this._parcelAction(e.id,"undo_delivery",{parcel_id:e.id},i.undoInferredFailed)};keepInferred=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_delivery:!0},i.keepInferredFailed)};renderDetailsDialog(){return l`<parcels-details-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-return=${this._onOpenReturn}
    ></parcels-details-dialog>`}renderReturnDialog(){return l`<parcels-return-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-parcel=${this._onOpenParcel}
    ></parcels-return-dialog>`}_opener(){let e=this.shadowRoot?.activeElement;return e instanceof HTMLElement?e:this.focusFallback()}_onOpenParcel(e){let n=this.snapshot?.parcels.find(s=>s.id===e.detail),r=this._opener();n&&r&&this.openDetails(n,r)}_onOpenReturn(e){let n=this.snapshot?.returns.find(s=>s.id===e.detail),r=this._opener();n&&r&&this.openReturn(n,r)}async _parcelAction(e,n,r,s){if(!this._busyParcels.has(e)){this._busyParcels=new Set([...this._busyParcels,e]);try{await this.callService(n,r,s)}finally{let o=new Set(this._busyParcels);o.delete(e),this._busyParcels=o}}}_onDialogError(e){this.showActionError(e.detail)}};function tt(){let t=document.activeElement;return!t||t===document.body}function un(t){if(typeof t!="object"||t===null||Array.isArray(t))throw new Error(i.configInvalid);return t}function pn(t){let e=t.title;if(e!=null){if(typeof e!="string")throw new Error(i.configTitle);return e.trim()}}function hn(t){return typeof t.type=="string"?t.type:""}function _o(t){let e=t.appearance??"card";if(e!=="card"&&e!=="plain")throw new Error(i.configAppearance);return e}function nr(t){let e=un(t),n=e.show_archived??!0;if(typeof n!="boolean")throw new Error(i.configShowArchived);return{type:hn(e),title:pn(e),show_archived:n}}function rr(t){let e=un(t);return{type:hn(e),title:pn(e),appearance:_o(e)}}function ir(t){let e=un(t);return{type:hn(e),title:pn(e)}}var Nl=/^person\.[a-z0-9_]+$/;function sr(t){let e=un(t),n=e.person??null;if(n!==null&&(typeof n!="string"||!Nl.test(n)))throw new Error(i.configPerson);let r=e.hide_when_empty??!0;if(typeof r!="boolean")throw new Error(i.configHideWhenEmpty);return{type:hn(e),title:pn(e),person:n,hide_when_empty:r,appearance:_o(e)}}function Ee(t,e){return t===void 0?e:t||null}var Dl=600,Fl=616,Hl={weekday:"short"},Ul={day:"numeric"},zl={weekday:"long",day:"numeric",month:"long"},Bl={weekday:"long",day:"numeric",month:"short"},or=class extends Ae{static properties={_config:{state:!0},_weekOffset:{state:!0},_narrow:{state:!0},_refreshing:{state:!0}};static styles=[F,Ke,R`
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
    `];_resizeObserver=null;_resizeFrame=0;_layoutCache=null;_attentionCache=null;constructor(){super(),this._config=nr({}),this._weekOffset=0,this._narrow=!1,this._refreshing=!1}static getStubConfig(){return{}}setConfig(e){this._config=nr(e)}getCardSize(){let e=this._layout();if(!e)return 4;if(this._narrow){let n=e.perDay.reduce((s,o)=>s+o.length,0);return 9+(e.items.some(Te)?1:0)+n}return 3+Math.max(1,e.lanes)}getGridOptions(){return{columns:"full",rows:"auto",min_columns:6}}connectedCallback(){super.connectedCallback(),typeof ResizeObserver<"u"&&(this._resizeObserver??=new ResizeObserver(e=>{let n=e[e.length-1]?.contentRect.width??0;cancelAnimationFrame(this._resizeFrame),this._resizeFrame=requestAnimationFrame(()=>this._measure(n))}),this._resizeObserver.observe(this))}disconnectedCallback(){super.disconnectedCallback(),this._resizeObserver?.disconnect(),cancelAnimationFrame(this._resizeFrame)}firstUpdated(e){super.firstUpdated(e),this._measure(this.getBoundingClientRect().width)}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback]")}_measure(e){e<=0||(e<Dl?this._narrow=!0:e>=Fl&&(this._narrow=!1))}_monday(e){return J(me(e.settings.today),7*this._weekOffset)}_layout(){let e=this.snapshot;if(!e)return null;let n=this._monday(e),r=this._config.show_archived,s=this._filter,o=this._layoutCache;if(o&&o.snapshot===e&&o.monday===n&&o.showArchived===r&&o.filter===s)return o.layout;let a=ws(this.filterParcels(e,e.parcels),n,{today:e.settings.today,timeZone:e.settings.time_zone},{showArchived:r},this.filterReturns(e,e.returns));return this._layoutCache={snapshot:e,monday:n,showArchived:r,filter:s,layout:a},a}render(){let e=this.snapshot,n=this._layout(),r=Ee(this._config.title,i.defaultWeekTitle),s=n?C(n.start,n.end,this.locale,hi):"";return l`<ha-card>
        <div class="header">
          <div class="heading">
            ${r?l`<h2 class="title" tabindex="-1">${r}</h2>`:c}
            ${s?l`<p class="range" aria-live="polite">${s}</p>`:c}
            ${e?this._renderAttention(e):c}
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
              aria-label=${i.calendarFeed}
              title=${i.calendarFeed}
              aria-haspopup="dialog"
              data-calendar-feed
              @click=${this._openFeed}
            >
              <ha-icon icon="mdi:calendar-export" aria-hidden="true"></ha-icon>
            </button>
            <button type="button" class="btn" data-focus-fallback @click=${this._openAdd}>
              <ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon>${i.addParcel}
            </button>
          </div>
        </div>
        ${this._renderFilters()} ${this.renderBanners()}
        ${e&&n?l`${this._narrow?this._renderStacked(e,n,s):this._renderGrid(e,n,s)}${this._renderLater(e,n)}${this._renderNotMine(e,n)}`:l`<div class="content">${this.renderLoading()}</div>`}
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
      ></parcels-feed-dialog>`}_renderAttention(e){let n=this._attentionCount(e),r=e.settings.user_is_admin?uo(e):e.merge_suggestions.length;if(n===0&&r===0)return c;let s=n?l`<button
          type="button"
          class="link-btn attention-link"
          title=${i.attentionLabel}
          @click=${this._showAttention}
        >
          ${n===1?i.attentionOne:p(i.attentionMany,{count:n})}
        </button>`:c,o=r?l`<button
          type="button"
          class="link-btn"
          title=${i.attentionReviewLabel}
          @click=${this._showReview}
        >
          ${r===1?i.attentionReviewOne:p(i.attentionReview,{count:r})}
        </button>`:c,a=n&&r?l`<span aria-hidden="true"> · </span>`:c;return l`<p class="attention">${s}${a}${o}</p>`}_attentionCount(e){let n=this._attentionCache;if(n&&n.snapshot===e)return n.count;let r={today:e.settings.today,timeZone:e.settings.time_zone},s=$s(e.parcels,r);return this._attentionCache={snapshot:e,count:s},s}_showAttention(){this.setFilter("attention"),this._thisWeek(),this._focusAttention()}_focusAttention(){this.updateComplete.then(()=>{let e=this.renderRoot.querySelector(".chip.attention");e?.scrollIntoView?.({block:"nearest"}),e?.querySelector("button.chip-main")?.focus({preventScroll:!0})})}_renderLater(e,n){if(this._filter!=="attention")return c;let r={today:e.settings.today,timeZone:e.settings.time_zone},s=xs(e.parcels,n.end,r);if(!s)return c;let{count:o,first:a}=s,d=G(me(e.settings.today),me(a))/7;return l`<p class="later">
      <button
        type="button"
        class="link-btn"
        title=${i.attentionLaterLabel}
        @click=${()=>this._showWeek(d)}
      >
        ${o===1?i.attentionLaterOne:p(i.attentionLater,{count:o})}
      </button>
    </p>`}_renderNotMine(e,n){let r={today:e.settings.today,timeZone:e.settings.time_zone},s=ks(e.parcels,n.start,r);return s.length?l`<p class="later not-mine">
      ${i.notMineLine}
      ${B(s,o=>o.id,(o,a)=>{let d=k(o);return l`${a?l`<span aria-hidden="true"> · </span>`:c}<button
              type="button"
              class="link-btn"
              title=${i.notMineOpenTitle}
              aria-label=${p(i.notMineOpenLabel,{title:d})}
              data-not-mine=${o.id}
              @click=${u=>this.openDetails(o,u.currentTarget)}
            >
              ${d}
            </button>`})}
    </p>`:c}_showWeek(e){this._weekOffset=e,this._focusAttention()}_showReview(){lo()||this.showActionError(i.reviewCardMissing)}_renderGrid(e,n,r){let s=this.locale,o=e.settings.today,a=n.items.length===0,u={"grid-template-columns":n.busy.map(h=>h||a?"minmax(0, 1fr)":"minmax(0, 0.6fr)").join(" "),"grid-template-rows":`auto repeat(${Math.max(1,n.lanes)}, auto)`};return l`<div
      class="grid"
      role="group"
      aria-label=${p(i.weekOf,{range:r})}
      style=${Z(u)}
    >
      ${n.days.map((h,g)=>l`<div
            class="day-bg ${h===o?"today":""}"
            style=${Z({"grid-column":String(g+1)})}
            aria-hidden="true"
          ></div>`)}
      ${n.days.map((h,g)=>l`<div
            class="day-head ${h===o?"today":""}"
            style=${Z({"grid-column":String(g+1)})}
            aria-current=${h===o?"date":c}
          >
            <span class="dow" aria-hidden="true">${T(h,s,Hl)}</span>
            <span class="dom" aria-hidden="true">${T(h,s,Ul)}</span>
            <span class="sr-only">${T(h,s,zl)}</span>
          </div>`)}
      ${a?l`<p class="week-empty">${this._emptyText()}</p>`:c}
      ${B(n.items,Kt,h=>this._chip(h,!1,{"grid-column":`${h.startCol+1} / ${h.endCol+2}`,"grid-row":String(h.lane+2)}))}
    </div>`}_renderStacked(e,n,r){let s=this.locale,o=e.settings.today,a=this._filter!=="all"&&n.items.length===0;return l`${a?l`<p class="week-empty stacked">${this._emptyText()}</p>`:c}
      <ol class="days" aria-label=${p(i.weekOf,{range:r})}>
      ${n.days.map((d,u)=>{let h=n.perDay[u]??[],g=h.filter(Te),m=g.length?h.filter(_=>!Te(_)):h,f=d===o;return l`${g.length?this._renderLateGroup(g,u):c}<li
          class="day ${m.length?"":"compact"} ${f?"today":""}"
          aria-current=${f?"date":c}
        >
          <p class="day-label">
            ${T(d,s,Bl)}${f?l`<span class="badge info">${i.todayTag}</span>`:c}
          </p>
          ${m.length?l`<ul class="day-chips">
                ${B(m,Kt,_=>l`<li>${this._chip(_,!0,void 0,u)}</li>`)}
              </ul>`:l`<span class="muted">${i.noDeliveriesThisDay}</span>`}
        </li>`})}
    </ol>`}_renderLateGroup(e,n){return l`<li class="day late-group">
      <p class="day-label">${i.lateGroup}</p>
      <ul class="day-chips">
        ${B(e,Kt,r=>l`<li>${this._chip(r,!0,void 0,n)}</li>`)}
      </ul>
    </li>`}_chip(e,n,r,s){if(e.type==="return")return Vt(e.ret,{locale:this.locale,today:this.snapshot?.settings.today??"",position:r,onOpen:this.openReturn});let o=e.continuesBefore&&(!n||s===e.startCol),a=e.continuesAfter&&(!n||s===e.endCol);return Xe(e.parcel,{locale:this.locale,placement:e.placement,continuesBefore:o,continuesAfter:a,showRange:n,members:e.members,possibly:this.possiblyFor(e.members),busy:e.members.some(d=>this._busyParcels.has(d.id)),position:r,onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}_renderFilters(){return l`<div class="filters" role="group" aria-label=${i.filterLabel}>
      ${Yn.map(e=>l`<button
            type="button"
            class="filter-btn"
            aria-pressed=${this._filter===e?"true":"false"}
            title=${Ys[e]??c}
            @click=${()=>this.setFilter(e)}
          >
            ${Xt[e]}
          </button>`)}
    </div>`}_emptyText(){return this._filter==="all"?i.noDeliveriesThisWeek:i.filterEmptyWeek}_previousWeek(){this._weekOffset-=1}_nextWeek(){this._weekOffset+=1}_thisWeek(){this._weekOffset=0}async _refresh(){if(!this._refreshing){this._refreshing=!0;try{await this.callService("refresh",{},i.refreshFailed)}finally{this._refreshing=!1}}}_openAdd(e){let n=e.currentTarget;this.renderRoot.querySelector("parcels-add-dialog")?.open(()=>{n.isConnected&&n.focus()})}_openFeed(e){let n=e.currentTarget;this.renderRoot.querySelector("parcels-feed-dialog")?.open(()=>{n.isConnected&&n.focus()})}_onAddError(e){this.showActionError(e.detail)}};D("parcels-week-card",or);ve("parcels-week-card",i.weekCardName,i.weekCardDescription);var ar=class extends Ae{static properties={_config:{state:!0}};static styles=[F,Ke,Mt,R`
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
    `];_listCache=null;constructor(){super(),this._config=rr({})}static getStubConfig(){return{}}setConfig(e){this._config=rr(e),this.setAppearance(this._config.appearance)}getCardSize(){let e=this._list()?.boxes;return e?1+Math.max(1,e.length):3}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}focusFallback(){return this.renderRoot.querySelector("button.chip-main")??this.renderRoot.querySelector(".content")}_list(){let e=this.snapshot;if(!e)return null;let n=this._filter,r=this._listCache;if(r?.snapshot===e&&r.filter===n)return r;let s=Ui(e.parcels),o=this.filterParcels(e,s);return this._listCache={snapshot:e,filter:n,boxes:zt(o),hidden:s.length-o.length},this._listCache}render(){let e=this._list(),n=Ee(this._config.title,i.defaultListTitle);return l`<ha-card>
        ${n?l`<div class="header"><h2 class="title" tabindex="-1">${n}</h2></div>`:c}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderList(e.boxes,e.hidden):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderFilterNote(e){return e===0||this._filter==="all"?c:l`<p class="filter-note">
      ${p(i.filterNote,{filter:Xt[this._filter]})} ·
      <button type="button" class="link-btn" @click=${this._showAll}>${i.filterShowAll}</button>
    </p>`}_showAll=()=>{this.setFilter("all")};_renderList(e,n){if(!e.length)return l`${this._renderFilterNote(n)}
        <p class="empty">${n>0?i.noUndatedMatch:i.noUndatedParcels}</p>`;let r=this.locale;return l`${this._renderFilterNote(n)}
      <ul class="list">
      ${B(e,s=>s.parcel.id,({parcel:s,members:o})=>l`<li>
            ${Xe(s,{locale:r,showStatus:!0,showEstimate:!0,statusIcon:this._config.appearance==="plain",members:o,possibly:this.possiblyFor(o),busy:o.some(a=>this._busyParcels.has(a.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
          </li>`)}
    </ul>`}};D("parcels-list-card",ar);ve("parcels-list-card",i.listCardName,i.listCardDescription);function bo(t,e){return e===null||t.length===0||t.includes(e)}function vo(t){return t.window_start??t.window_end??"~"}function Ce(t,e){return t<e?-1:t>e?1:0}function Wl(t,e){return+(e.placement.kind==="late")-+(t.placement.kind==="late")||Ce(vo(t.parcel),vo(e.parcel))||Ce(k(t.parcel).toLowerCase(),k(e.parcel).toLowerCase())||Ce(t.parcel.id,e.parcel.id)}function jl(t,e,n){if(!ee(t)||t.status==="ready_for_pickup")return null;let r=O(t),s=I(t.status_time,n),o=t.status==="attempted"?t.next_attempt:null,a={parcel:t,from:null,windowStart:null,windowEnd:null,attempt:!1,more:0};if(o&&(!r||!s||v(r.end,s)<=0))return v(o,e)>0?{...a,day:o,attempt:!0}:null;if(!r||v(r.end,e)<=0)return null;let d=r.start===r.end;return{...a,day:r.end,from:d?null:r.start,windowStart:d?t.window_start:null,windowEnd:d?t.window_end:null}}function Kl(t,e,n){let r=t.map(a=>jl(a,e,n)).filter(a=>a!==null).sort((a,d)=>v(a.day,d.day)||Ce(a.windowStart??a.windowEnd??"~",d.windowStart??d.windowEnd??"~")||Ce(k(a.parcel).toLowerCase(),k(d.parcel).toLowerCase())||Ce(a.parcel.id,d.parcel.id)),s=r[0];if(!s)return null;let o=new Set(r.filter(a=>a.day===s.day).map(a=>a.parcel.shipment_group??a.parcel.id));return{...s,more:o.size-1}}function yo(t,e){return t!==null&&v(t.from,e)<=0&&v(t.to,e)>=0}function wo(t,e){let{today:n,time_zone:r}=t.settings,s={today:n,timeZone:r},o=t.parcels.filter(m=>!m.archived&&bo(m.owners,e)),a=new Map,d=[],u=[];for(let m of o){let f=m.status==="out_for_delivery"&&I(m.status_time,r)===n,_=fe(m,s);f&&!yo(_,n)&&(_={kind:"eta",from:n,to:n}),yo(_,n)&&(f||_.kind!=="eta"||_.to===n)?(a.set(m.id,_),d.push(m)):u.push(m)}let h=zt(d).map(m=>({...m,placement:a.get(m.parcel.id)})).sort(Wl),g=t.returns.filter(m=>!m.archived&&m.day===n&&bo(m.owners,e)).sort((m,f)=>Ce(se(m).toLowerCase(),se(f).toLowerCase())||Ce(m.id,f.id));return{boxes:h,returns:g,next:Kl(u,n,r)}}function lr(t){return t.boxes.length===0&&t.returns.length===0&&t.next===null}function ko(t,e){return t===J(e,1)}var Gl="card-visibility-changed",dr=class extends Ae{static properties={_config:{state:!0},preview:{type:Boolean},editMode:{type:Boolean}};static styles=[F,Ke,Mt,R`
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
    `];connectedWhileHidden=!0;_viewCache=null;constructor(){super(),this._config=sr({}),this.preview=!1,this.editMode=!1}static getStubConfig(){return{}}setConfig(e){this._config=sr(e),this.setAppearance(this._config.appearance)}getCardSize(){if(this._shouldHide())return 0;let e=this._view();return e?1+Math.max(1,e.boxes.length+e.returns.length)+(e.next?1:0):2}getGridOptions(){return{columns:12,rows:"auto",min_columns:3}}_view(){let e=this.snapshot;if(!e)return null;let n=this._config.person,r=this._viewCache;if(r?.snapshot===e&&r.person===n)return r.view;let s=wo(e,n);return this._viewCache={snapshot:e,person:n,view:s},s}_settingUp(){if(this.preview||this.editMode)return!0;let e=this.parentNode;return(e?.host??e)?.localName!=="hui-card"}_shouldHide(){if(!this._config.hide_when_empty||this._settingUp())return!1;let e=this._view();return e?lr(e):this._snapshots.error===null}connectedCallback(){super.connectedCallback(),this.requestUpdate()}updated(e){super.updated(e),this._syncHidden()}_syncHidden(){let e=this._shouldHide();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent(Gl,{bubbles:!0,composed:!0,detail:{value:!e}})))}render(){if(this._shouldHide())return c;let e=this._view(),n=Ee(this._config.title,i.defaultTodayTitle);return l`<ha-card>
        ${n?l`<div class="header">
                <h2 class="title" tabindex="-1">${n}</h2>
              </div>`:c}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderView(e):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderView(e){let r=this.snapshot.settings.today,s=this.locale,o=e.boxes.length===0&&e.returns.length===0,a=this._settingUp();return l`${o?l`<p class="empty">${i.todayNothing}</p>`:l`<ul class="list">
            ${B(e.boxes,d=>d.parcel.id,({parcel:d,members:u,placement:h})=>l`<li>
                  ${Xe(d,{locale:s,placement:h,showStatus:!0,statusIcon:this._config.appearance==="plain",members:u,possibly:this.possiblyFor(u),busy:u.some(g=>this._busyParcels.has(g.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
                </li>`)}
            ${B(e.returns,d=>d.id,d=>l`<li>${Vt(d,{locale:s,today:r,onOpen:this.openReturn})}</li>`)}
          </ul>`}
    ${e.next?this._renderNext(e.next,r):c}
    ${a&&this._config.hide_when_empty&&lr(e)?l`<p class="note">${i.todayHiddenNote}</p>`:c}`}_renderNext(e,n){let r=this.locale,s=e.from?C(e.from,e.day,r):ko(e.day,n)?i.tomorrow:T(e.day,r),o=q(e.windowStart,e.windowEnd,r);o&&(s=`${s} ${o}`),e.attempt&&(s=`${s} \xB7 ${i.nextAttempt}`);let a=k(e.parcel),d=e.parcel;return l`<p class="next">
      <span class="next-label">${i.todayNext}</span>
      ${d.restricted?l`<span class="next-title">${a}</span>`:l`<button
              type="button"
              class="link-btn next-title"
              aria-haspopup="dialog"
              data-next=${d.id}
              @click=${u=>this.openDetails(d,u.currentTarget)}
            >
              ${a}
            </button>`}
      <span class="next-when">· ${s}</span>
      ${e.more?l`<span class="next-more">${p(i.todayNextMore,{count:e.more})}</span>`:c}
    </p>`}};D("parcels-today-card",dr);ve("parcels-today-card",i.todayCardName,i.todayCardDescription);var ge="unread-emails";function _t(t){return`ignored-sender:${t}`}function mn(t){return t.sender_org||t.sender_domain||t.sender}function ql(t){let e=t.suggestion;return e?t.fill?!0:e.carrier&&!Object.hasOwn(he,e.carrier)?!1:e.kind==="customer_return"||e.tracking_numbers.length>0||e.order_numbers.length>0||!!e.amazon_shipment_id||!!e.reference:!1}var nt=["review","filtered"],Vl=new Set(["not_parcel","unknown"]),Yl={weekday:"short",day:"numeric",month:"short"};function $o(t){return N(t.received??t.created)??-1/0}function xo(t){return[...t].sort((e,n)=>$o(n)-$o(e)||(e.id<n.id?-1:e.id>n.id?1:0))}function Ql(t){return[...t].sort((e,n)=>(n.day??"").localeCompare(e.day??"")||(e.id<n.id?-1:e.id>n.id?1:0))}function cr(t,e){if(!t.has(e))return t;let n=new Map(t);return n.delete(e),n}function Zl(t,e){let n=typeof t=="object"&&t!==null?t.parcel_id:void 0;return typeof n=="string"?[n]:e}var ur=class extends gt{static properties={_config:{state:!0},_tab:{state:!0},_editing:{state:!0},_editForm:{state:!0},_editProblem:{state:!0},_busyItems:{state:!0},_itemErrors:{state:!0},_hidden:{state:!0},_confirmClearAll:{state:!0},_confirmTrust:{state:!0},_confirmIgnore:{state:!0},_status:{state:!0},_handingOff:{state:!0},_staying:{state:!0}};static styles=[F,R`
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
    `];connectedWhileHidden=!0;_focusedItem=null;_listCache=null;_visibleCache=null;_clearingAll=!1;_decision=null;_handOffPending=!1;constructor(){super(),this._config=ir({}),this._tab="review",this._editing=null,this._editForm=Tn(null),this._editProblem=null,this._busyItems=new Set,this._itemErrors=new Map,this._hidden=new Map,this._confirmClearAll=!1,this._confirmTrust=null,this._confirmIgnore=null,this._status=null,this._handingOff=!1,this._staying=!1}static getStubConfig(){return{}}setConfig(e){this._config=ir(e)}getCardSize(){if(!this._visible())return 0;let e=this._visibleLists();if(!e)return 3;let n=this._shownTab(),r=n==="review"?e.review.length+e.suggestions.length+(this._unreadEmails()?1:0):e.filtered.length,s=n==="filtered"?this._ignoredSenders().length:0;return 2+2*Math.max(1,r)+(s?2+s:0)}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}hassChanged(){this._syncVisibility()}connectedCallback(){super.connectedCallback(),window.addEventListener(sn,this._onShowReview)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(sn,this._onShowReview)}_onShowReview=e=>{e.defaultPrevented||!this._visible()||(e.preventDefault(),this._tab="review",this.scrollIntoView?.({block:"start"}),this.updateComplete.then(()=>this.renderRoot.querySelector("#tab-review, #panel-review")?.focus({preventScroll:!0})))};_admin(){let e=this.snapshot;return e?e.settings.user_is_admin:this.hass?.user?.is_admin===!0}_hasContent(){let e=this.snapshot;return this._admin()||e!==null&&(e.merge_suggestions.length>0||this._actionError!==null||this._status!==null)}_visible(){return this._handingOff||this._staying||this._hasContent()}_shownTab(){return this._admin()?this._tab:"review"}_syncVisibility(){let e=!this._visible();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent("card-visibility-changed",{bubbles:!0,composed:!0,detail:{value:!e}})))}_lists(){let e=this.snapshot;return e?(this._listCache?.snapshot!==e&&(this._listCache={snapshot:e,review:xo(e.review),suggestions:Ql(e.merge_suggestions),filtered:xo(e.filtered)}),this._listCache):null}_visibleLists(){let e=this._lists();if(!e)return null;let n=this._hidden;if(this._visibleCache?.lists!==e||this._visibleCache.hidden!==n){let r=this.snapshot;this._visibleCache={lists:e,hidden:n,visible:{review:rn(e.review,n,r),suggestions:rn(e.suggestions,n,r),filtered:rn(e.filtered,n,r)}}}return this._visibleCache.visible}_unreadEmails(){let e=this.snapshot;return e&&e.unread_emails.count>0&&!nn(this._hidden,ge,e)?e.unread_emails:null}_ignoredSenders(){let e=this.snapshot;if(!e?.ignored_senders.length)return[];let n=this._hidden;return n.size?e.ignored_senders.filter(r=>!nn(n,_t(r.domain),e)):e.ignored_senders}_listed(e){if(e===ge)return(this.snapshot?.unread_emails.count??0)>0;if(this.snapshot?.ignored_senders.some(r=>_t(r.domain)===e))return!0;let n=this._lists();return n?[...n.review,...n.suggestions,...n.filtered].some(r=>r.id===e):!1}willUpdate(e){super.willUpdate(e);let n=this.shadowRoot?.activeElement,r=n instanceof HTMLElement?n.closest("[data-item-id]"):null;if(r){let o=[...this.renderRoot.querySelectorAll("[data-item-id]")].filter(a=>!a.closest("[hidden]"));this._focusedItem={id:r.dataset.itemId??"",index:o.indexOf(r)}}else this._focusedItem=null;this._hidden=to(this._hidden,this.snapshot),this._confirmClearAll&&!this._visibleLists()?.filtered.length&&(this._confirmClearAll=!1,n instanceof HTMLElement&&n.closest(".confirm")&&this._focusAfterUpdate("#panel-filtered"));let s=this._lists();if(s){let o=new Set([...s.review,...s.suggestions,...s.filtered].map(a=>a.id));this._listed(ge)&&o.add(ge);for(let a of this.snapshot?.ignored_senders??[])o.add(_t(a.domain));this._editing!==null&&!o.has(this._editing)&&(this._editing=null,this._editProblem=null);for(let a of this._itemErrors.keys())o.has(a)||(this._itemErrors=cr(this._itemErrors,a))}this._staying&&this.snapshot?.merge_suggestions.length&&(this._staying=!1),this._settleDecision(),this._startsHandOff()&&(this._handingOff=!0,this._handOffPending=!0)}updated(e){super.updated(e),this._syncVisibility(),this._handOffPending&&(this._handOffPending=!1,this._handOff());let n=this._focusedItem;if(this._focusedItem=null,!n||this.shadowRoot?.activeElement||!tt())return;let r=this._shownTab(),o=[...this.renderRoot.querySelector(`#panel-${r}`)?.querySelectorAll("[data-item-id]")??[]];(o.find(d=>d.dataset.itemId===n.id)??o[Math.min(Math.max(n.index,0),o.length-1)]??this.renderRoot.querySelector(`#tab-${r}, #panel-${r}`))?.focus()}render(){if(!this._visible())return c;let e=this._visibleLists(),n=Ee(this._config.title,i.defaultReviewTitle);return l`<ha-card>
      ${n?l`<div class="header"><h2 class="title">${n}</h2></div>`:c}
      ${this.renderBanners()}
      ${e?this._renderLists(e):l`<div class="content">${this.renderLoading()}</div>`}
    </ha-card>`}_renderLists(e){let n=this._renderReviewList(e.review,e.suggestions);return this._admin()?l`${this._renderTabs(e.review.length+e.suggestions.length+(this._unreadEmails()?1:0),e.filtered.length)}
      <div
        class="panel"
        role="tabpanel"
        id="panel-review"
        aria-labelledby="tab-review"
        tabindex="0"
        ?hidden=${this._tab!=="review"}
      >
        ${n}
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
        ${n}
      </div>`}_renderTabs(e,n){let r=s=>p(i.tabCount,{label:s==="review"?i.tabReview:i.tabFiltered,count:s==="review"?e:n});return l`<div
      class="tabs"
      role="tablist"
      aria-label=${i.reviewTabs}
      @keydown=${this._onTabKeyDown}
    >
      ${nt.map(s=>{let o=this._tab===s;return l`<button
          type="button"
          class="tab"
          role="tab"
          id="tab-${s}"
          data-tab=${s}
          aria-selected=${o?"true":"false"}
          aria-controls="panel-${s}"
          tabindex=${o?"0":"-1"}
          @click=${this._onTabClick}
        >
          ${r(s)}
        </button>`})}
    </div>`}_renderReviewList(e,n){let r=this.snapshot?.settings,s=r?no(r.ai_queue,r.ai_queue_seconds):null,o=s?l`<p class="hint queue-hint">${s}</p>`:c,a=this._renderStatus("review"),d=this._unreadEmails();return!e.length&&!n.length&&!d?l`${a}${o}<p class="empty">${i.emptyReview}</p>`:l`${a}${o}<div class="items">
      ${d?this._renderUnreadEmails(d):c}
      ${B(n,u=>u.id,(u,h)=>this._renderMergeSuggestion(u,h))}
      ${B(e,u=>u.id,(u,h)=>this._renderReviewItem(u,h))}
    </div>`}_renderUnreadEmails(e){let n=this._busyItems.has(ge)?"true":"false",r=e.newest?H(e.newest,this.locale):"";return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${ge}
      aria-labelledby="unread-emails-title"
      aria-busy=${n}
    >
      <h3 class="subject" id="unread-emails-title">${io(e)}</h3>
      ${r?l`<p class="meta">
            ${p(e.count===1?i.receivedOn:i.unreadNewest,{date:r})}
          </p>`:c}
      <p class="hint">${i.unreadHint}</p>
      ${this._renderError(ge)}
      <div class="row-actions">
        <button
          type="button"
          class="btn primary"
          title=${i.unreadRetryHint}
          aria-disabled=${n}
          @click=${this._retryUnread}
        >
          ${i.retry}
        </button>
        <button
          type="button"
          class="btn"
          title=${i.unreadDismissHint}
          aria-disabled=${n}
          @click=${this._dismissUnread}
        >
          ${i.dismiss}
        </button>
      </div>
    </article>`}_renderMergeSuggestion(e,n){let r=this.locale,o=this._busyItems.has(e.id)?"true":"false",a=`suggestion-subject-${n}`,d=ht(e.parcel,r),u=Ht(e.reason),h=this.snapshot?.settings,g=h?[...e.candidates].sort(Mn(e.parcel,{today:h.today,timeZone:h.time_zone})):e.candidates;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${a}
      aria-busy=${o}
    >
      <div class="item-head">
        <span class="badge warning">${i.possibleDuplicate}</span>
      </div>
      <h3 class="subject" id=${a}>
        ${p(i.suggestionTitle,{parcel:Qe(e.parcel,r).title})}
      </h3>
      <p class="subject-lines">${this._renderLines(e.parcel)}</p>
      ${u?l`<p class="meta">${p(i.reasonIs,{reason:u})}</p>`:c}
      <p class="hint">${i.suggestionHint}</p>
      <ul class="candidates">
        ${g.map(m=>{let f=ht(m,r);return l`<li class="candidate">
            <span class="grow">${this._renderLines(m)}</span>
            <button
              type="button"
              class="btn"
              aria-label=${p(i.mergeSuggestedLabel,{candidate:f,title:d})}
              aria-disabled=${o}
              @click=${()=>this._decide(e,"suggestion/accept",{suggestion_id:e.id,parcel_id:m.id},_=>({parcels:Zl(_,[m.id,e.parcel.id]),message:i.reviewDoneMerged}))}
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
          aria-label=${p(i.keepApartLabel,{title:d})}
          aria-disabled=${o}
          @click=${()=>this._decide(e,"suggestion/dismiss",{suggestion_id:e.id},()=>({parcels:[e.parcel.id],message:i.reviewDoneKeptApart}))}
        >
          ${i.keepApart}
        </button>
      </div>
    </article>`}_renderLines(e){let n=Qe(e,this.locale),r=pt(e,this.locale);return l`<span class="block"><strong>${n.title}</strong> · ${n.when}</span>
      <span class="meta block">${n.carrier}</span>
      ${r?l`<span class="meta block">${r}</span>`:c}
      ${n.emails?l`<span class="meta block">${n.emails}</span>`:c}
      <span class="meta block items-line">${n.items??n.noItems}</span>`}_renderStatus(e){let n=this._status?.tab===e?this._status:null;return l`<div class="action-status" role="status">
      ${n?l`<div class="alert">
            <ha-icon icon=${n.icon} aria-hidden="true"></ha-icon>
            <span class="grow">${n.text}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}_renderFilteredList(e){return l`${this._renderStatus("filtered")}
      <p class="hint filtered-hint">${i.filteredHint}</p>
      ${e.length?l`${this._renderClearAll()}
            <div class="items">
            ${B(e,n=>n.id,(n,r)=>this._renderFilteredItem(n,r))}
          </div>`:l`<p class="empty">${i.emptyFiltered}</p>`}
      ${this._renderIgnoredSenders()}`}_renderIgnoredSenders(){let e=this._ignoredSenders();return e.length?l`<section class="ignored" aria-labelledby="ignored-senders-title">
      <h3 class="section-label" id="ignored-senders-title">${i.ignoredSenders}</h3>
      <p class="hint">${i.ignoredSendersHint}</p>
      <ul class="candidates">
        ${B(e,n=>n.domain,n=>{let r=_t(n.domain),s=this._busyItems.has(r)?"true":"false";return l`<li
              class="ignored-sender"
              tabindex="-1"
              data-item-id=${r}
              aria-busy=${s}
            >
              <div class="candidate">
                <span class="grow">${n.domain}</span>
                <button
                  type="button"
                  class="btn"
                  aria-label=${p(i.stopIgnoringLabel,{domain:n.domain})}
                  aria-disabled=${s}
                  @click=${()=>{this._unignore(n.domain)}}
                >
                  ${i.stopIgnoring}
                </button>
              </div>
              ${this._renderError(r)}
            </li>`})}
      </ul>
    </section>`:c}_renderClearAll(){return this._confirmClearAll?l`<div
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
      </div>`}_renderHead(e,n,r=c){let s=ao({subject:e.subject,removed:e.removed===!0});return l`<div class="item-head">
        <span class="sender">${e.sender||e.sender_domain}</span>${r}
      </div>
      <h3 class="subject" id=${n}>${s}</h3>`}_renderError(e){let n=this._itemErrors.get(e);return n?l`<div class="alert error" role="alert">
          <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${n}</span>
        </div>`:c}_renderReviewItem(e,n){let r=this.locale,s=this._busyItems.has(e.id),o=this._editing===e.id,a=`review-subject-${n}`,d=e.received??e.created,u=yi(e.reason),h=[d?p(i.receivedOn,{date:H(d,r)}):"",e.mailbox_owner?p(i.mailboxOf,{owner:e.mailbox_owner}):"",u?p(i.reasonIs,{reason:u}):""].filter(Boolean),g=e.source==="ai"?l`<span class="badge ai" title=${i.aiSuggestionLabel}>
            ${i.aiBadge}<span class="sr-only">, ${i.aiSuggestionLabel}</span>
          </span>`:c;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${a}
      aria-busy=${s?"true":"false"}
    >
      ${this._renderHead(e,a,g)}
      ${h.length?l`<p class="meta">${h.join(" \xB7 ")}</p>`:c}
      ${e.authenticated?c:l`<div class="alert warning">
            <ha-icon icon="mdi:shield-alert-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              <strong class="block">${i.unverifiedSender}</strong>
              ${e.trusted_sender?p(i.trustedSenderNote,{domain:mn(e)}):i.unverifiedSenderHint}
            </span>
          </div>`}
      ${e.checks?this._renderChecks(e.checks):c}
      ${e.errors.length?this._renderFailedChecks(e.errors):c}
      ${e.notes.length?this._renderNotes(e.notes):c}
      ${o?this._renderEditForm(e,s):this._renderSuggestion(e.suggestion)}
      ${this._renderError(e.id)} ${o?c:this._renderReviewActions(e,s)}
    </article>`}_renderChecks(e){return l`<details class="checks">
      <summary>${i.senderChecks}</summary>
      <dl class="facts">
        ${oo(e).map(([n,r])=>l`<dt>${n}</dt><dd>${r}</dd>`)}
      </dl>
    </details>`}_renderFailedChecks(e){return l`<details class="checks">
      <summary>${i.failedChecks}</summary>
      <ul class="codes">
        ${e.map(n=>{let r=ki(n);return l`<li><code>${n}</code>${r?`: ${r}`:c}</li>`})}
      </ul>
    </details>`}_renderNotes(e){return l`<details class="checks">
      <summary>${i.aiNotes}</summary>
      <p class="hint">${i.aiNotesHint}</p>
      <ul class="codes">
        ${e.map(n=>{let r=wi(n);return l`<li><code>${n}</code>${r?`: ${r}`:c}</li>`})}
      </ul>
    </details>`}_renderSuggestion(e){if(!e)return l`<p class="hint section-label">${i.noSuggestion}</p>`;let n=this.locale,r=O(e),s=[[i.fieldKind,dt(e.kind)||null],[i.fieldMerchant,e.merchant],[i.fieldCarrier,A({carrier:e.carrier,carrier_name:null})],[i.fieldTrackingNumbers,e.tracking_numbers.join(", ")||null],[i.fieldOrderNumbers,e.order_numbers.join(", ")||null],[i.fieldReference,e.reference],[e.kind==="customer_return"?i.pickup:i.expected,r?C(r.start,r.end,n,Yl):null],[i.timeWindow,q(e.window_start,e.window_end,n)],[i.pickupPoint,e.pickup_point],[i.pickupCode,e.pickup_code],[i.items,e.items.length?l`<ul>
              ${e.items.map(o=>l`<li>${o}</li>`)}
            </ul>`:null]];return l`<p class="section-label">${i.suggestion}</p>
      <dl class="facts">
        ${s.filter(([,o])=>o!==null&&o!=="").map(([o,a])=>l`<dt>${o}</dt><dd>${a}</dd>`)}
      </dl>`}_renderReviewActions(e,n){let r=n?"true":"false",s=mn(e),o=ql(e),a=e.known_sender?i.dismissKnownHint:e.free_mail?i.dismissFreeMailHint:null,d=`dismiss-hint-${e.id}`;return l`<div class="row-actions">
      ${o?l`<button
            type="button"
            class="btn primary"
            aria-disabled=${r}
            @click=${()=>this._accept(e)}
          >
            ${i.accept}
          </button>`:c}
      <button
        type="button"
        class=${o?"btn":"btn primary"}
        data-edit
        aria-disabled=${r}
        @click=${()=>this._startEdit(e)}
      >
        ${i.edit}
      </button>
      <button
        type="button"
        class="btn"
        aria-describedby=${a?d:c}
        aria-disabled=${r}
        @click=${()=>this._command(e.id,"review/dismiss",{review_id:e.id})}
      >
        ${i.dismiss}
      </button>
      ${e.trusted_sender||e.fill||a?c:l`<button
            type="button"
            class="btn"
            data-trust
            title=${p(i.trustSenderHint,{domain:s})}
            aria-disabled=${r}
            aria-expanded=${e.authenticated?c:this._confirmTrust===e.id?"true":"false"}
            @click=${()=>this._askTrust(e)}
          >
            ${i.trustSender}
          </button>`}
      ${a?c:l`<button
            type="button"
            class="btn danger"
            data-ignore
            title=${p(i.ignoreSenderHint,{domain:s})}
            aria-disabled=${r}
            aria-expanded=${this._confirmIgnore===e.id?"true":"false"}
            @click=${()=>this._askIgnore(e)}
          >
            ${i.ignoreSender}
          </button>`}
    </div>
    ${a?l`<p class="hint" id=${d}>${p(a,{domain:s})}</p>`:c}
    ${this._confirmTrust===e.id?this._renderTrustConfirm(e,s,n):c}
    ${this._confirmIgnore===e.id?this._renderIgnoreConfirm(e,s,n):c}`}_renderIgnoreConfirm(e,n,r){let s=`ignore-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${s}
      @keydown=${o=>this._onIgnoreKeyDown(o,e.id)}
    >
      <p id=${s}>${p(i.ignoreQuestion,{domain:n})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${r?"true":"false"}
          @click=${()=>this._ignore(e)}
        >
          ${p(i.ignoreConfirm,{domain:n})}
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
    </div>`}_renderTrustConfirm(e,n,r){let s=`trust-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${s}
      @keydown=${o=>this._onTrustKeyDown(o,e.id)}
    >
      <p id=${s}>${p(i.trustQuestion,{domain:n})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${r?"true":"false"}
          @click=${()=>{this._trust(e)}}
        >
          ${p(i.trustConfirm,{domain:n})}
        </button>
        <button type="button" class="btn" data-trust-cancel @click=${()=>this._cancelTrust(e.id)}>
          ${i.cancel}
        </button>
      </div>
    </div>`}_renderEditForm(e,n){let r=this._editForm,s=this._editProblem,o=Object.keys(Ct).filter(h=>!Vl.has(h)||h===r.kind);o.includes(r.kind)||o.unshift(r.kind);let a=Et();r.carrier&&!Object.hasOwn(he,r.carrier)&&a.unshift({id:r.carrier,name:r.carrier});let d=(h,g,m="text")=>{let f=s?.field===h;return l`<label class="field">
        <span class="field-label">${g}</span>
        <input
          type=${m}
          name=${h}
          autocomplete="off"
          .value=${M(r[h])}
          aria-invalid=${f?"true":"false"}
          aria-describedby=${f?"edit-error":c}
          @input=${this._onEditInput}
        />
      </label>`},u=(h,g,m)=>l`<label class="field">
      <span class="field-label">${g}</span>
      <textarea
        name=${h}
        rows="2"
        autocomplete="off"
        spellcheck="false"
        .value=${M(r[h])}
        aria-describedby=${m}
        @input=${this._onEditInput}
      ></textarea>
    </label>`;return l`<form id="edit-form" class="edit-form" novalidate @submit=${this._submitEdit}>
      <div class="form-grid">
        <label class="field">
          <span class="field-label">${i.fieldKind}</span>
          <select name="kind" data-first @change=${this._onEditInput}>
            ${o.map(h=>l`<option value=${h} ?selected=${h===r.kind}>
                  ${dt(h)||h}
                </option>`)}
          </select>
        </label>
        ${d("merchant",i.fieldMerchant)}
        <label class="field">
          <span class="field-label">${i.fieldCarrier}</span>
          <select name="carrier" @change=${this._onEditInput}>
            <option value="" ?selected=${r.carrier===""}>${i.carrierUnknown}</option>
            ${a.map(h=>l`<option value=${h.id} ?selected=${h.id===r.carrier}>
                  ${h.name}
                </option>`)}
          </select>
        </label>
        <div class="field">
          ${u("tracking_numbers",i.fieldTrackingNumbers,"edit-hint-tracking")}
          <p class="hint" id="edit-hint-tracking">${i.hintList}</p>
        </div>
        <div class="field">
          ${u("order_numbers",i.fieldOrderNumbers,"edit-hint-orders")}
          <p class="hint" id="edit-hint-orders">${i.hintList}</p>
        </div>
        ${d("reference",i.fieldReference)}
        ${d("eta_start",i.fieldEtaStart,"date")}
        ${d("eta_end",i.fieldEtaEnd,"date")}
        ${d("window_start",i.fieldWindowStart,"time")}
        ${d("window_end",i.fieldWindowEnd,"time")}
        ${d("pickup_point",i.fieldPickupPoint)}
        ${d("pickup_code",i.fieldPickupCode)}
        <label class="field wide">
          <span class="field-label">${i.fieldItems}</span>
          <textarea
            name="items"
            rows="3"
            .value=${M(r.items)}
            aria-describedby="edit-hint-items"
            @input=${this._onEditInput}
          ></textarea>
          <span class="hint" id="edit-hint-items">${i.hintItems}</span>
        </label>
      </div>
      ${s?l`<div class="alert error" id="edit-error" role="alert">
            <span class="grow">${s.message}</span>
          </div>`:c}
      <div class="row-actions">
        <button type="submit" class="btn primary" aria-disabled=${n?"true":"false"}>
          ${i.acceptWithChanges}
        </button>
        <button type="button" class="btn" @click=${()=>this._cancelEdit(e.id)}>
          ${i.cancel}
        </button>
      </div>
    </form>`}_renderFilteredItem(e,n){let r=`filtered-subject-${n}`,s=e.received??e.created,o=this._busyItems.has(e.id);return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${r}
      aria-busy=${o?"true":"false"}
    >
      ${this._renderHead(e,r)}
      ${s?l`<p class="meta">
            ${p(i.receivedOn,{date:H(s,this.locale)})}
          </p>`:c}
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-disabled=${o?"true":"false"}
          @click=${()=>this._command(e.id,"review/restore",{filtered_id:e.id})}
        >
          ${i.restore}
        </button>
        <button
          type="button"
          class="btn"
          title=${i.clearHint}
          aria-disabled=${o?"true":"false"}
          @click=${()=>this._command(e.id,"filtered/clear",{filtered_id:e.id})}
        >
          ${i.clear}
        </button>
      </div>
    </article>`}_selectTab(e,n){this._tab=e,n&&this.updateComplete.then(()=>this.renderRoot.querySelector(`#tab-${e}`)?.focus())}_onTabClick(e){let n=e.currentTarget.dataset.tab;this._selectTab(n,!1)}_onTabKeyDown(e){let n=nt.indexOf(this._tab),r=getComputedStyle(e.currentTarget).direction==="rtl",s;switch(e.key){case"ArrowRight":s=n+(r?-1:1);break;case"ArrowLeft":s=n+(r?1:-1);break;case"Home":s=0;break;case"End":s=nt.length-1;break;default:return}e.preventDefault();let o=nt[(s+nt.length)%nt.length];o&&this._selectTab(o,!0)}_focusAfterUpdate(e){this.updateComplete.then(()=>this.renderRoot.querySelector(e)?.focus())}_askClearAll(){this._confirmClearAll=!0,this._focusAfterUpdate("#clear-all-cancel")}_cancelClearAll(){this._confirmClearAll=!1,this._focusAfterUpdate("#clear-all")}_onConfirmKeyDown(e){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelClearAll())}async _clearAll(){let e=this.hass,n=this._visibleLists()?.filtered.map(r=>r.id)??[];if(!(!e||this._clearingAll||!n.length)){this._clearingAll=!0,this._confirmClearAll=!1,this._hidden=Xn(this._hidden,n),this._focusAfterUpdate("#panel-filtered");try{await j(e,"filtered/clear_all"),this._hidden=er(this._hidden,n,this.snapshot,r=>this._listed(r))}catch(r){this._hidden=Jn(this._hidden,n),this.showActionError(p(i.actionFailed,{message:ne(r)}))}finally{this._clearingAll=!1}}}_focusInItem(e,n){this.updateComplete.then(()=>{let r=this.renderRoot.querySelector(`[data-item-id="${CSS.escape(e)}"]`);(r?.querySelector(n)??r)?.focus()})}_startEdit(e){this._busyItems.has(e.id)||(this._editing=e.id,this._editForm=Tn(e.suggestion),this._editProblem=null,this._itemErrors=cr(this._itemErrors,e.id),this._focusInItem(e.id,"[data-first]"))}_cancelEdit(e){this._editing=null,this._editProblem=null,this._focusInItem(e,"[data-edit]")}_onEditInput(e){let n=e.currentTarget,r=n.name;this._editForm={...this._editForm,[r]:n.value},this._editProblem=null}_submitEdit(e){e.preventDefault();let n=this._editing;if(n===null||this._busyItems.has(n))return;let r=Ot(this._editForm);if(r){this._editProblem=r,this._focusInItem(n,`[name="${r.field}"]`);return}this._command(n,"review/accept",{review_id:n,overrides:di(this._editForm)},{onSuccess:()=>{this._editing===n&&(this._editing=null)}})}_accept(e){this._command(e.id,"review/accept",{review_id:e.id})}_askTrust(e){if(!this._busyItems.has(e.id)){if(this._confirmIgnore=null,e.authenticated){this._trust(e);return}this._confirmTrust=e.id,this._focusInItem(e.id,"[data-trust-cancel]")}}_cancelTrust(e){this._confirmTrust=null,this._focusInItem(e,"[data-trust]")}_onTrustKeyDown(e,n){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelTrust(n))}async _trust(e){let n=mn(e);this._confirmTrust=null,this._status=null,this._focusInItem(e.id,"[data-trust]"),await this._command(e.id,"review/trust_sender",{review_id:e.id},{hide:!1,onSuccess:r=>{let s=r??{};this._status={icon:"mdi:shield-check-outline",text:ro({domain:s.domain??n,added:s.added??0,rechecking:s.rechecking??0,kept:s.kept??0}),tab:"review"}}})}_askIgnore(e){this._busyItems.has(e.id)||(this._confirmTrust=null,this._confirmIgnore=e.id,this._focusInItem(e.id,"[data-ignore-cancel]"))}_cancelIgnore(e){this._confirmIgnore=null,this._focusInItem(e,"[data-ignore]")}_onIgnoreKeyDown(e,n){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelIgnore(n))}_ignore(e){let n=mn(e);this._confirmIgnore=null,this._status=null,this._command(e.id,"review/ignore_sender",{review_id:e.id},{onSuccess:r=>{let s=r??{};this._status={icon:"mdi:email-off-outline",text:p(i.ignoreDone,{domain:typeof s.domain=="string"&&s.domain?s.domain:n}),tab:"review"}}})}async _unignore(e){let n=_t(e);this._status=null,await this._command(n,"sender/unignore",{domain:e},{onSuccess:r=>{this._status={icon:"mdi:email-check-outline",text:p(i.unignoreDone,{domain:Hs(r).domain||e}),tab:"filtered"}}})}async _retryUnread(){this._status=null,await this._command(ge,"mail/retry_failed",{},{hide:!1,onSuccess:e=>{this._status={icon:"mdi:email-sync-outline",text:so(Fs(e)),tab:"review"}}})}async _dismissUnread(){await this._command(ge,"mail/dismiss_failed",{})}_dismissStatus(){this._status=null,this.keepFocus(()=>this.messageFocusTarget())}messageFocusTarget(){return this.renderRoot.querySelector(`#panel-${this._shownTab()}`)}_decide(e,n,r,s){if(!this.hass||this._busyItems.has(e.id)||this._hidden.has(e.id))return;this._admin()||(this._status=null);let o=null,a=this._command(e.id,n,r,{onSuccess:d=>{o=s(d)}}).then(()=>o);this._decision={suggestionId:e.id,done:a}}_settleDecision(){let e=this._decision;e&&this._hasContent()&&!this.snapshot?.merge_suggestions.some(n=>n.id===e.suggestionId)&&(this._decision=null)}_startsHandOff(){return!this._handingOff&&!this._staying&&!this.hidden&&!this._hasContent()&&!!(this.shadowRoot?.activeElement||this._decision!==null&&tt())}async _handOff(){let e=this._decision,n=e?await e.done:null;if(this._decision===e&&(this._decision=null),await new Promise(s=>setTimeout(s,0)),!this.isConnected||this._hasContent()||!this.shadowRoot?.activeElement&&!tt()){this._handingOff=!1;return}let r=n?.message??i.reviewDoneNothing;co({parcels:n?.parcels??[],message:r})||(n&&(this._status={icon:"mdi:check",text:n.message,tab:"review"}),this._staying=!0,this.keepFocus(()=>this.messageFocusTarget())),this._handingOff=!1}async _command(e,n,r,{hide:s=!0,onSuccess:o}={}){let a=this.hass;if(!(!a||this._busyItems.has(e)||this._hidden.has(e))){this._busyItems=new Set([...this._busyItems,e]),this._itemErrors=cr(this._itemErrors,e),s&&(this._hidden=Xn(this._hidden,[e]));try{let d=await j(a,n,r);s&&(this._hidden=er(this._hidden,[e],this.snapshot,u=>this._listed(u))),o?.(d)}catch(d){this._hidden=Jn(this._hidden,[e]);let u=p(i.actionFailed,{message:ne(d)});this._listed(e)?this._itemErrors=new Map([...this._itemErrors,[e,u]]):this.showActionError(u)}finally{let d=new Set(this._busyItems);d.delete(e),this._busyItems=d}}}};D("parcels-review-card",ur);ve("parcels-review-card",i.reviewCardName,i.reviewCardDescription);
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
