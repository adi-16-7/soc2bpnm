declare module 'bpmn-js/lib/Viewer' {
  export default class BpmnJS {
    constructor(options: any)
    importXML(xml: string): Promise<any>
    get<T = any>(name: string): T
    destroy(): void
  }
}
