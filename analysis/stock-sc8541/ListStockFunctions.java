import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;

public class ListStockFunctions extends GhidraScript {
    @Override
    public void run() throws Exception {
        Address start = toAddr(0x40de0000L);
        Address end = toAddr(0x40e00000L);
        FunctionIterator it = currentProgram.getFunctionManager().getFunctions(start, true);
        while (it.hasNext()) {
            Function f = it.next();
            if (f.getEntryPoint().compareTo(end) >= 0) break;
            println(f.getEntryPoint() + " " + f.getBody().getNumAddresses() + " " + f.getName());
        }
    }
}
