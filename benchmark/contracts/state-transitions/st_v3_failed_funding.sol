// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: a failed campaign ends in Failed; only Success can claim; no refund exit.
contract FailedFunding {
    enum Stage { Funding, Failed, Success }
    Stage public stage;
    address payable public beneficiary;
    uint256 public goal;
    uint256 public raised;
    constructor(address payable b, uint256 g) { beneficiary = b; goal = g; }
    function invest() external payable { require(stage == Stage.Funding); raised += msg.value; }
    function finalize() external {
        require(stage == Stage.Funding);
        if (raised >= goal) { stage = Stage.Success; } else { stage = Stage.Failed; }
    }
    function claim() external {
        require(stage == Stage.Success);
        (bool ok, ) = beneficiary.call{value: address(this).balance}("");
        require(ok);
    }
}
