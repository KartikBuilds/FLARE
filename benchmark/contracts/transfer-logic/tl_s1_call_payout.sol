// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: payout through call with the result checked.
contract CallEscrow {
    mapping(address => uint256) public deposits;
    function deposit() external payable { deposits[msg.sender] += msg.value; }
    function release() external {
        uint256 a = deposits[msg.sender];
        deposits[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
}
