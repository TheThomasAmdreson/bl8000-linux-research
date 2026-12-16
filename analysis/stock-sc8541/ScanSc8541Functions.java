import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;

public class ScanSc8541Functions extends GhidraScript {
    @Override
    public void run() throws Exception {
        Address start = toAddr(0x40de0000L);
        Address end = toAddr(0x40e00000L);
        DecompInterface d = new DecompInterface();
        d.openProgram(currentProgram);
        FunctionIterator it = currentProgram.getFunctionManager().getFunctions(start, true);
        while (it.hasNext() && !monitor.isCancelled()) {
            Function f = it.next();
            if (f.getEntryPoint().compareTo(end) >= 0) break;
            DecompileResults r = d.decompileFunction(f, 20, monitor);
            if (r == null || !r.decompileCompleted() || r.getDecompiledFunction() == null) continue;
            String c = r.getDecompiledFunction().getC();
            if (c.toLowerCase().contains("sc8541") || c.contains("dvchg")) {
                println("\nFUNCTION " + f.getEntryPoint() + " " + f.getName());
                println(c);
            }
        }
        d.dispose();
    }
}
