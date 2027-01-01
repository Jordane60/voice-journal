  extra() {
    const s = this.state, e = this.shown(), n = s.entries.filter((x) => x.d === 0).length;
    if (s.pulling !== null && s.pulling !== undefined) return { reading: false, canEdit: false };
    return e ? {} : { reading: true, capText: s.rec ? 'Listening' : n + ' entries today' };
  }
  renderVals() { return { ...this.shell(), ...this.extra() }; }
}
