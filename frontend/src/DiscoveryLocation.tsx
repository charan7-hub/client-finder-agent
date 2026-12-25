import {useEffect, useState} from "react";
import {Circle, MapContainer, Marker, TileLayer, useMap, useMapEvents} from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import {api} from "./api";

export type Place = {label:string; latitude:number; longitude:number};

const pin = L.divIcon({className:"location-pin", html:"<span></span>", iconSize:[22,22], iconAnchor:[11,22]});
const countryCodes = "AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW".split(" ");
const regionNames = new Intl.DisplayNames(["en"], {type:"region"});
const countries = countryCodes.map(code=>[code,regionNames.of(code)||code]).sort((a,b)=>a[1].localeCompare(b[1]));

function Recenter({place}:{place:Place|null}){
  const map=useMap();
  useEffect(()=>{
    if(place) map.setView([place.latitude,place.longitude],12);
  },[map,place]);
  return null;
}

function MapPicker({onPick}:{onPick:(p:Place)=>void}){
  useMapEvents({click:e=>onPick({label:"Map selection",latitude:e.latlng.lat,longitude:e.latlng.lng})});
  return null;
}

export function DiscoveryLocation({place,onChange,radius}:{place:Place|null;onChange:(p:Place|null)=>void;radius:number}){
  const [postal,setPostal]=useState("");
  const [country,setCountry]=useState("IN");
  const [results,setResults]=useState<Place[]>([]);
  const [message,setMessage]=useState("");
  const [busy,setBusy]=useState(false);
  const [tileError,setTileError]=useState(false);
  const [selectedIndex,setSelectedIndex]=useState("");
  async function search(){
    if(!postal.trim()){setMessage("Enter a ZIP or PIN code.");return;}
    setBusy(true);setMessage("");setResults([]);
    try{
      const response=await api("/geography/postal?"+new URLSearchParams({postal_code:postal.trim(),country}));
      setResults(response);
      if(response.length===1){onChange(response[0]);setMessage("Location selected.");}
      else setMessage(response.length?"Choose the matching location.":"No matching postal code found. Check the country and code.");
    }catch(e){setMessage(String(e));}finally{setBusy(false);}
  }
  return <div className="location-picker">
    <div className="location-search">
      <label>Country<select disabled={busy} value={country} onChange={e=>{setCountry(e.target.value);setResults([]);setMessage("");onChange(null);}}>
        {countries.map(([code,label])=><option key={code} value={code}>{label}</option>)}
      </select></label>
      <label>ZIP / PIN code<input disabled={busy} value={postal} onChange={e=>{setPostal(e.target.value);setResults([]);setMessage("");onChange(null);}} placeholder="e.g. 560001" onKeyDown={e=>{if(e.key==="Enter"){e.preventDefault();void search()}}}/></label>
      <button type="button" className="primary" disabled={busy} onClick={()=>void search()}>{busy?"Searching…":"Find location"}</button>
    </div>
    {message&&<p role="status" className="muted">{message}</p>}
    {results.length>1&&<label>Matching locations<select value={selectedIndex} onChange={e=>{setSelectedIndex(e.target.value);onChange(results[Number(e.target.value)]);setMessage("Location selected.")}}>
      <option value="" disabled>Select a location</option>{results.map((r,i)=><option key={i} value={i}>{r.label}</option>)}
    </select></label>}
    <div className="map-frame">
      <MapContainer center={[20.5937,78.9629]} zoom={5} scrollWheelZoom={false}>
        <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          eventHandlers={{tileerror:()=>setTileError(true),tileload:()=>setTileError(false)}}/>
        <Recenter place={place}/><MapPicker onPick={onChange}/>
        {place&&<><Marker position={[place.latitude,place.longitude]} icon={pin}/>
          <Circle center={[place.latitude,place.longitude]} radius={radius} pathOptions={{color:"#175b50",fillColor:"#67ad96",fillOpacity:0.18}}/></>}
      </MapContainer>
    </div>
    {tileError&&<p className="muted">Map tiles could not load. Check your internet connection. Postal search can still be used.</p>}
    <p className="muted">{place?"Selected: "+place.label:"Search a postal code or click the map to select a search centre."}</p>
  </div>;
}
