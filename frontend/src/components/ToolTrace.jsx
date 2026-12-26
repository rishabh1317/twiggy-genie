
const labels={
    search_restaurants:"Searching restaurants",
    get_menu:"Checking menu",
    add_to_cart:"Updating cart",
    view_cart:"Reading cart",
    preview_order:"Preparing order preview",
    place_order:"Placing order",
    track_order:"Tracking order",
    cancel_order:"Cancelling order"
};

export default function ToolTrace({tools}){

    if(!tools.length){
        return null;
    }

    return (
        <div className="border rounded-lg p-3 space-y-2 bg-white">

            <p className="text-xs font-semibold text-gray-500">
                MCP TOOL ACTIVITY
            </p>

            {tools.map((tool,index)=>(
                <div key={index} className="flex items-center gap-2 text-sm">

                    <span className={
                        tool.status==="running"
                        ?"text-orange-500"
                        :tool.status==="success"
                        ?"text-green-600"
                        :"text-red-600"
                    }>
                        {tool.status==="running"?"◌":
                         tool.status==="success"?"✓":"✕"}
                    </span>

                    <span>
                        {labels[tool.name]||tool.name}
                    </span>

                    {tool.duration_ms!==undefined&&(
                        <span className="ml-auto text-gray-400">
                            {Math.round(tool.duration_ms)} ms
                        </span>
                    )}

                </div>
            ))}

        </div>
    );
}
