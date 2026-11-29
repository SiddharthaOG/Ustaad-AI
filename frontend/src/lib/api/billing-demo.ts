import type { BillExtractionResponse } from "./contracts";

export const demoBillExtraction: BillExtractionResponse = {
  transcript: "Ramesh Kumar. Replaced one 35 microfarad capacitor, used two metres of copper wire, and charged for inspection and fitting.",
  customer: "Ramesh Kumar",
  items: [
    { name: "Capacitor 35µF", qty: "1", unit: "piece", unit_price: "450.00", kind: "part", needs_confirmation: false },
    { name: "Copper wire", qty: "2", unit: "metre", unit_price: "80.00", kind: "part", needs_confirmation: false },
    { name: "Inspection & fitting", qty: "1", unit: "job", unit_price: "350.00", kind: "labour", needs_confirmation: false },
  ],
  unsupported_mentions: [],
  total: null,
  total_complete: false,
  provider: "demo-fixture",
  latency_ms: 360,
};

/** Story-specific sample repair items for the A Day at the Workshop roleplay. */
export const demoWorkshopBillExtraction: BillExtractionResponse = {
  transcript: "Ramesh Kumar. Replaced one outdoor fan motor, used one fan motor connector, and charged for electrical inspection and fitting.",
  customer: "Ramesh Kumar",
  items: [
    { name: "Outdoor fan motor", qty: "1", unit: "piece", unit_price: "1850.00", kind: "part", needs_confirmation: false },
    { name: "Fan motor connector", qty: "1", unit: "piece", unit_price: "180.00", kind: "part", needs_confirmation: false },
    { name: "Electrical inspection & fitting", qty: "1", unit: "job", unit_price: "650.00", kind: "labour", needs_confirmation: false },
  ],
  unsupported_mentions: [],
  total: null,
  total_complete: false,
  provider: "demo-fixture",
  latency_ms: 0,
};


/** Scenario-specific illustrative billing fixtures; not real repair records. */
export const demoAmitBillExtraction: BillExtractionResponse = {
 transcript:"Amit Verma. Qualified technician safety inspection and professional diagnostic visit. No DIY repair was performed.",customer:"Amit Verma",
 items:[{name:"Qualified technician safety inspection",qty:"1",unit:"job",unit_price:"450.00",kind:"labour",needs_confirmation:false},{name:"Professional diagnostic visit",qty:"1",unit:"job",unit_price:"350.00",kind:"labour",needs_confirmation:false}],
 unsupported_mentions:[],total:null,total_complete:false,provider:"demo-fixture",latency_ms:0
};
export const demoImranBillExtraction: BillExtractionResponse = {
 transcript:"Farah Khan. Commercial refrigerator service visit with illustrative gasket, temperature sensor and inspection labour.",customer:"Farah Khan",
 items:[{name:"Refrigerator door gasket",qty:"1",unit:"piece",unit_price:"1250.00",kind:"part",needs_confirmation:false},{name:"Temperature sensor",qty:"1",unit:"piece",unit_price:"850.00",kind:"part",needs_confirmation:false},{name:"Cooling-system inspection",qty:"1",unit:"job",unit_price:"500.00",kind:"labour",needs_confirmation:false}],
 unsupported_mentions:[],total:null,total_complete:false,provider:"demo-fixture",latency_ms:0
};
