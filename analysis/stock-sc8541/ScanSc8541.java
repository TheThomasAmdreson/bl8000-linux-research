// Export strings, xrefs, and decompiled caller functions related to SC8541.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.DataIterator;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import java.util.LinkedHashMap;
import java.util.Map;

public class ScanSc8541 extends GhidraScript {
    @Override
    public void run() throws Exception {
        Listing listing = currentProgram.getListing();
        Map<String, Function> functions = new LinkedHashMap<>();
        DataIterator it = listing.getDefinedData(true);
        while (it.hasNext() && !monitor.isCancelled()) {
            Data d = it.next();
            Object value = d.getValue();
            if (!(value instanceof String)) continue;
            String s = (String) value;
            if (!s.toLowerCase().contains("sc8541")) continue;
            println("STRING " + d.getMinAddress() + " " + s);
            ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(d.getMinAddress());
            while (refs.hasNext()) {
                Reference ref = refs.next();
                Function f = getFunctionContaining(ref.getFromAddress());
                if (f != null && !f.isExternal())
                    functions.put(f.getEntryPoint().toString(), f);
            }
        }
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        for (Function f : functions.values()) {
            println("\nFUNCTION " + f.getEntryPoint() + " " + f.getName());
            DecompileResults r = decomp.decompileFunction(f, 60, monitor);
            if (r != null && r.decompileCompleted() && r.getDecompiledFunction() != null)
                println(r.getDecompiledFunction().getC());
            else
                println("DECOMPILE FAILED: " + (r == null ? "no result" : r.getErrorMessage()));
        }
        decomp.dispose();
    }
}
